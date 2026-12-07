"""Distributor: the total AC setpoint over several sets (SPEC-meerdere-sets §4, M7b).

Pure and deterministic. The controller (one, on the P1) asks a total AC power ``target``
(+ charge, − deliver, E2); the distributor decides which sets work and how much each does.

* Ranking (§4.3): charging lowest SOC first; delivering sets with own solar (> 50 W) first,
  then highest SOC. Equal SOC (< 1 point): the larger set, then the lower number.
* Adding and removing (§4.4): add the next set above 85 % of what the active sets can do
  (15 s), at once above 100 % (3 s); remove the last one when the rest can do it at 60 %
  (120 s). One change per step, never during a start-up.
* Minimum on 5 min, off 60 s (§4.5); a set that becomes full, empty, offline or unavailable
  leaves at once.
* Start-up (§4.6): a new set counts as started at half of its setpoint; until then the started
  sets cover for it (``transition``). Not started within 15 s: failed, blocked 5 min, next set.
* Share (§4.7): by capacity, pulled towards the average SOC (k = 2); own solar passes through
  first; capped at each set's maximum with the rest moved on; a share under 100 W goes to the
  others; rounded to 10 W.
* A swap (§4.3) when a waiting set is ≥ 5 points better: first on, then the old one off.
* Preferred set (OPDRACHT-verdeler-voorkeursset): ranked before the SOC, so it works first in
  both directions and is removed last; filled first in the share, the others get at least their
  minimum. No SOC swap away from it; it takes over again (first on, then the old one off) once it
  has room again: at least ``swap_kwh`` and 5 points to its limit, so a set at its edge does not
  come back for every percent. *All sets active* and *equal power* go before it in the share.
* Invariants (§4.2) are checked every step and counted.

M7b: in shadow mode the twin of each set follows its own setpoint. M7c: live too, on the
measured power of each set.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

ADD_SHARE: Final = 0.85
ADD_AFTER: Final = 15.0
ADD_FAST_SHARE: Final = 1.0
ADD_FAST_AFTER: Final = 3.0
REMOVE_SHARE: Final = 0.60
REMOVE_AFTER: Final = 120.0
MIN_ON: Final = 300.0
MIN_OFF: Final = 60.0
START_TIMEOUT: Final = 15.0
COLD_TIMEOUT: Final = 45.0
"""A start from idle (0 W): an 800 Plus needed more than 15 s after a few seconds at 0 W (live, 4-12)."""
START_SHARE: Final = 0.5
BLOCK_AFTER_FAIL: Final = 300.0
PATIENT_MAX: Final = 120.0
"""A kept slow start longer than this is not learned as a start time."""
BLOCK_FIRST_FAIL: Final = 60.0
"""The first failed start within an hour blocks shorter."""
SWAP_SOC: Final = 5.0
SWAP_KWH: Final = 0.4
"""Default of ``Distributor.swap_kwh``; small sets (1.92 kWh) swapped every ~25 min at 200 W with 5 % alone."""
EQUAL_SOC: Final = 1.0
BALANCE_K: Final = 2.0
MIN_SHARE_W: Final = 100
PV_FIRST_W: Final = 50.0
FAST_STAGGER: Final = 3.0
TAKEOVER_W: Final = 50.0
"""A set that charges or delivers at least this much is running: the distributor takes it over."""
ROUND_W: Final = 10
EFFICIENT_STEP: Final = 2.0
"""PU5: at equal SOC the set with the better measured efficiency first, from this many points
difference (a light preference: small differences are noise)."""

NORMAL: Final = "normal"
PLANNED: Final = "planned"
"""Grid charging or export by the planner: a stable setpoint, add without waiting (§4.11)."""
FAST: Final = "fast"
"""Fast charge / discharge: every available set at its maximum, 3 s apart (§4.10)."""


@dataclass(frozen=True, slots=True)
class DistSet:
    """What the distributor needs from one set (in shadow mode: from its twin)."""

    key: str
    number: int
    soc: float
    capacity_kwh: float
    max_charge: float
    """W now; 0 = cannot charge (full, too cold, offline, ...)."""
    max_deliver: float
    power: float
    """AC power now, + charging (measured, or the twin's)."""
    pv: float = 0.0
    """Own solar on the DC input (W)."""
    standby: bool = False
    """In standby (smartMode 0): a start from here is a cold start (M7c §9)."""
    startup_s: float | None = None
    """Start time of the model from the device table, until one is learned."""
    cold_startup_s: float | None = None
    """The same from 0 W; None = ``startup_s``."""
    eta_charge: float | None = None
    eta_deliver: float | None = None
    """Measured efficiency of the set (T4 counters); None until learned (PU5)."""
    room_charge_kwh: float | None = None
    room_deliver_kwh: float | None = None
    """kWh until its max / min SOC; None = unknown (a preferred set then always counts)."""

    def eta(self, direction: int) -> float | None:
        return self.eta_charge if direction > 0 else self.eta_deliver

    def room(self, direction: int) -> float | None:
        return self.room_charge_kwh if direction > 0 else self.room_deliver_kwh

    def limit(self, direction: int) -> float:
        if direction > 0:
            return max(0.0, self.max_charge - self.pv)
        return max(0.0, self.max_deliver)


@dataclass(slots=True)
class _State:
    on_since: float | None = None
    off_since: float | None = None
    start_at: float | None = None
    """While starting: when the setpoint was first given."""
    blocked_until: float = 0.0
    starts: list[float] = field(default_factory=list)
    """Start-ups in the last hour (for the diagnostics)."""
    start_times: list[float] = field(default_factory=list)
    """Measured start times, s (last 10)."""
    cold_times: list[float] = field(default_factory=list)
    """M7c §9: measured start times from standby (last 10)."""
    warm_times: list[float] = field(default_factory=list)
    """Measured start times while awake (last 10)."""
    start_cold: bool = False
    model_startup: float | None = None
    model_cold: float | None = None
    failed: int = 0
    failed_at: list[float] = field(default_factory=list)
    woke_at: float | None = None
    patient: bool = False
    """Kept past its timeout (no other set could take over): its start time is still learned."""
    """While starting: when the set first showed power (progress: 15 s more from here)."""


@dataclass(frozen=True, slots=True)
class DistResult:
    setpoints: dict[str, int]
    transition: bool
    active: tuple[str, ...]
    adopted: tuple[str, ...] = ()
    """Sets taken over this step as they really run (start, or another controller switched)."""


class Distributor:
    def __init__(self) -> None:
        self.active: list[str] = []
        self.direction = 0
        self._states: dict[str, _State] = {}
        self._add_since: float | None = None
        self._add_fast_since: float | None = None
        self._remove_since: float | None = None
        self._swap_out: str | None = None
        self._last_add: float | None = None
        self._at: float | None = None
        self.swap_kwh = SWAP_KWH
        self.min_share: tuple[float, float] = (MIN_SHARE_W, MIN_SHARE_W)
        self.all_active = False
        """OPDRACHT-verdeler-opties §4 *All sets active*: add a set as soon as each can get its
        ``min_share`` (3 s apart), remove one only when they no longer can."""
        self.equal_power = False
        self.preferred: int | None = None
        """OPDRACHT-verdeler-voorkeursset: the number of the set that works first; None = by SOC."""
        """§4 *Equal power*: the same share for each active set instead of by capacity and SOC."""
        """Smallest share per direction (deliver, charge): the sets' min_power (MEET-W9 §7.1.4)."""
        """A swap also needs this many kWh difference (OPDRACHT-verdeler-opties §2); 0 = points only."""
        self.counts: dict[str, int] = {
            "added": 0,
            "added_fast": 0,
            "removed": 0,
            "swaps": 0,
            "failed_starts": 0,
            "violations": 0,
            "slow_starts": 0,
            "unblocked": 0,
        }
        self.transition_wh = 0.0
        """Grid energy while a set was starting (the started sets could not cover it), Wh."""
        self.last_violation: str | None = None
        self._last_share: dict[str, int] = {}
        self._fresh = True
        """Not started yet (or reset): the first step takes over the sets that really run."""
        self.takeover: dict[str, Any] | None = None
        self._last_real: tuple[str, ...] = ()
        self.counts["followed"] = 0
        self.counts["would_swap"] = 0
        self.would_swap: list[dict[str, Any]] = []
        """Shadow mode: when ZEPHYR would have swapped on its own (last 20), with the SOCs."""
        self._would_pair: tuple[str, str] | None = None
        self._follow = False
        self._by_key: Mapping[str, DistSet] = {}

    def learned_start(self, key: str) -> dict[str, float | None]:
        """M7c §9: median start time per set, cold (from standby) and awake; the model's until learned."""
        state = self._states.get(key)
        model = None if state is None else state.model_startup
        model_cold = None if state is None or state.model_cold is None else state.model_cold
        cold = None if state is None or not state.cold_times else statistics.median(state.cold_times)
        warm = None if state is None or not state.warm_times else statistics.median(state.warm_times)
        return {
            "cold_s": cold if cold is not None else (model_cold if model_cold is not None else model),
            "awake_s": warm if warm is not None else model,
        }

    def start_timeout(self, key: str, cold: bool) -> float:
        """How long a start may take before it failed: 15 s awake, from 0 W 45 s or twice the set's
        learned (or its model's) cold start time, whichever is longer. A slower model gets more
        room by itself instead of being blocked again and again."""
        if not cold:
            return START_TIMEOUT
        learned = self.learned_start(key)["cold_s"]
        return max(COLD_TIMEOUT, 2 * learned) if learned is not None else COLD_TIMEOUT

    def failed_last_hour(self, now: float) -> dict[str, int]:
        """Failed starts per set in the last hour (for the repair issue above 3)."""
        return {k: n for k, st in self._states.items() if (n := sum(1 for t in st.failed_at if now - t < 3600))}

    def reset(self) -> None:
        """Back to no active set (one set, standby, mode change)."""
        self.active.clear()
        self.direction = 0
        self._add_since = self._add_fast_since = self._remove_since = None
        self._swap_out = None
        self._fresh = True
        for state in self._states.values():
            state.start_at = None

    # --- helpers ---------------------------------------------------------------

    def _state(self, key: str) -> _State:
        return self._states.setdefault(key, _State())

    def _rank(self, sets: Sequence[DistSet], direction: int) -> list[DistSet]:
        # PU5: only when every set has a measured efficiency; otherwise as before.
        known = all(s.eta(direction) is not None for s in sets)

        def key(s: DistSet) -> tuple[float, float, float, float, float, int]:
            pv_first = 0.0 if direction < 0 and s.pv > PV_FIRST_W else 1.0
            first = 0.0 if self._prefers(s, direction) else 1.0
            soc = s.soc if direction > 0 else -s.soc
            eta = s.eta(direction)
            efficient = -round((eta or 0.0) * 100 / EFFICIENT_STEP) if known else 0.0
            return (pv_first, first, round(soc / EQUAL_SOC), efficient, -s.limit(direction), s.number)

        return sorted(sets, key=key)

    def _prefers(self, s: DistSet, direction: int) -> bool:
        """The preferred set, while it works or once it has room again (no return for every percent)."""
        if self.preferred is None or s.number != self.preferred:
            return False
        if s.key in self.active:
            return True
        room = s.room(direction)
        return room is None or room >= max(self.swap_kwh, SWAP_SOC / 100 * s.capacity_kwh) - 1e-9

    def preferred_view(self, sets: Sequence[DistSet]) -> dict[str, Any]:
        """The ranking per direction by set number, for the panel and the diagnosis."""
        return {
            "preferred": self.preferred,
            "rank": {"deliver": [s.number for s in self._rank(sets, -1)], "charge": [s.number for s in self._rank(sets, 1)]},
        }

    def blocked(self, key: str, now: float) -> bool:
        """Blocked after a failed start (§4.6)."""
        state = self._states.get(key)
        return state is not None and state.blocked_until > now

    def _available(self, s: DistSet, direction: int, now: float) -> bool:
        return s.limit(direction) > 0 and self._state(s.key).blocked_until <= now

    def _start(self, key: str, now: float) -> None:
        state = self._state(key)
        state.on_since = now
        state.start_at = now
        known = self._by_key.get(key)
        # Cold: in standby, or idle at 0 W (the set's own idle state needs as long as standby).
        state.start_cold = known is not None and (known.standby or abs(known.power) < TAKEOVER_W)
        state.woke_at = None
        state.patient = False
        state.starts = [t for t in state.starts if now - t < 3600] + [now]
        self.active.append(key)
        self._last_add = now
        self._add_since = self._add_fast_since = None

    def _stop(self, key: str, now: float) -> None:
        if key in self.active:
            self.active.remove(key)
        state = self._state(key)
        state.off_since = now
        state.on_since = None
        state.start_at = None
        if self._swap_out == key:
            self._swap_out = None

    # --- step -------------------------------------------------------------------

    def _adopt(self, now: float, keys: list[str], direction: int, real: Mapping[str, float], by_key: Mapping[str, DistSet]) -> None:
        """Take the sets that really run as the active ones, in their own direction (SPEC §7.2)."""
        ranked = [k for k in self._rank_keys(by_key, direction) if k in keys]
        for key in list(self.active):
            if key not in ranked:
                self._stop(key, now)
        for key in ranked:
            state = self._state(key)
            if key not in self.active:
                self.active.append(key)
                state.on_since = now
            state.start_at = None
        self.active.sort(key=ranked.index)
        self.direction = direction
        self._swap_out = None
        self._add_since = self._add_fast_since = self._remove_since = None
        self._last_share = {k: int(abs(real[k]) // ROUND_W * ROUND_W) for k in ranked}

    def step(
        self,
        now: float,
        target: int,
        sets: Sequence[DistSet],
        mode: str = NORMAL,
        *,
        real: Mapping[str, float] | None = None,
        follow: bool = False,
        cap: float | None = None,
    ) -> DistResult:
        """``real``: AC power the sets really run at (in shadow mode not the twins'); default their
        ``power``. ``follow``: shadow mode, another controller drives the sets: when it switches
        sets, follow it; ZEPHYR's own swaps are only counted (``would_swap``)."""
        dt = 0.0 if self._at is None else max(0.0, now - self._at)
        self._at = now
        by_key = {s.key: s for s in sets}
        self._by_key = by_key
        for one in sets:
            self._state(one.key).model_startup = one.startup_s
            self._state(one.key).model_cold = one.cold_startup_s
        direction = (target > 0) - (target < 0)
        demand = abs(target)
        self._follow = follow
        power = dict(real) if real is not None else {s.key: s.power for s in sets}
        running = sorted(k for k in by_key if abs(power.get(k, 0.0)) >= TAKEOVER_W)
        real_direction = (sum(power[k] for k in running) > 0) - (sum(power[k] for k in running) < 0)
        adopted: tuple[str, ...] = ()
        if self._fresh:
            self._fresh = False
            if running and real_direction:
                self._adopt(now, running, real_direction, power, by_key)
                adopted = tuple(self.active)
                self.takeover = {"at": now, "sets": list(adopted), "power": {k: round(power[k]) for k in adopted}}
            self._last_real = tuple(running)
        elif follow:
            if running and tuple(running) != self._last_real and (real_direction == self.direction or not self.active):
                self._adopt(now, running, real_direction, power, by_key)
                adopted = tuple(self.active)
                self.counts["followed"] += 1
            self._last_real = tuple(running)

        if direction == 0:
            # Nothing asked: every set to 0 W. Who was active stays known for a quick return in
            # the same direction (the minimum on-time keeps it), standby is the engine's job.
            for key in list(self.active):
                state = self._state(key)
                if key not in by_key or state.on_since is None or now - state.on_since >= MIN_ON:
                    self._stop(key, now)
            return self._result({}, sets, False, adopted=adopted)

        if direction != self.direction:
            # §4.8: all to 0, then the first set of the new direction; no minimum on-time.
            for key in list(self.active):
                self._stop(key, now)
            self.direction = direction
            self._add_since = self._add_fast_since = self._remove_since = None

        # §4.9: active sets that cannot work any more leave at once.
        for key in list(self.active):
            s = by_key.get(key)
            if s is None or s.limit(direction) <= 0:
                self._stop(key, now)

        # §4.6: start-up done or failed.
        for key in list(self.active):
            state = self._state(key)
            if state.start_at is None:
                continue
            s = by_key[key]
            share = self._last_share.get(key, 0)
            started = abs(share) > 0 and (s.power * direction) >= START_SHARE * abs(share)
            if started:
                took = round(now - state.start_at, 1)
                state.start_times = ([*state.start_times, took])[-10:]
                if state.start_cold:
                    state.cold_times = [*state.cold_times, took][-10:]
                else:
                    state.warm_times = [*state.warm_times, took][-10:]
                state.start_at = None
                if self._swap_out is not None:
                    self._stop(self._swap_out, now)
                    self.counts["swaps"] += 1
                continue
            if state.woke_at is None and s.power * direction >= TAKEOVER_W:
                state.woke_at = now  # progress: it shows power, give it 15 s more from here
            if state.patient:
                if now - state.start_at > PATIENT_MAX:
                    state.start_at = None  # too long to be a start time; it simply runs from here
                continue
            limit = self.start_timeout(key, state.start_cold)
            if state.woke_at is not None:
                limit = max(limit, state.woke_at - state.start_at + START_TIMEOUT)
            if now - state.start_at >= limit:
                others = [o for o in sets if o.key != key and o.key not in self.active and self._available(o, direction, now)]
                if not others and len(self.active) == 1:
                    # No other set can take over: keep this one (it may still come) rather than none
                    # at all, and learn its start time when it comes.
                    self.counts["slow_starts"] += 1
                    state.patient = True
                    continue
                state.failed += 1
                self.counts["failed_starts"] += 1
                state.failed_at = [t for t in state.failed_at if now - t < 3600] + [now]
                state.blocked_until = now + (BLOCK_FIRST_FAIL if len(state.failed_at) == 1 else BLOCK_AFTER_FAIL)
                self._stop(key, now)

        ranked = [s for s in self._rank(sets, direction) if self._available(s, direction, now)]
        if not ranked and not self.active:
            # Every set that could work is blocked after a failed start: never none at all (live 4-12:
            # 2.3 kW from the grid for minutes). The one whose block ends first tries again.
            blocked = [s for s in sets if s.limit(direction) > 0]
            if blocked:
                first = min(blocked, key=lambda s: self._state(s.key).blocked_until)
                self._state(first.key).blocked_until = now
                self.counts["unblocked"] += 1
                ranked = [first]
        waiting = [s for s in ranked if s.key not in self.active]
        starting = any(self._state(k).start_at is not None for k in self.active)

        if mode == FAST:
            # §4.10: every available set, 3 s apart, in ranking order.
            if waiting and (self._last_add is None or now - self._last_add >= FAST_STAGGER or not self.active):
                self._start(waiting[0].key, now)
                self.counts["added"] += 1
        elif not self.active:
            if waiting:
                self._start(waiting[0].key, now)
        elif not starting:
            self._adjust(now, demand, by_key, waiting, direction, immediate=mode == PLANNED)
        elif self.all_active:
            # *All sets active*: the next set starts 3 s later, not after the start of the previous one.
            candidate = next((s for s in waiting if self._rested(s.key, now)), None)
            self._adjust_all(now, demand, by_key, candidate, direction)

        shares = self._share(demand, direction, [by_key[k] for k in self.active], now)
        self._last_share = shares
        transition = any(self._state(k).start_at is not None for k in self.active)
        if transition:
            self._cover(shares, direction, by_key, cap)
            delivered = sum(max(0.0, by_key[k].power * direction) for k in self.active if k in by_key)
            self.transition_wh += max(0.0, demand - delivered) * dt / 3600
        setpoints = {k: v * direction for k, v in shares.items()}
        return self._result(setpoints, sets, transition, target, adopted)

    def _rested(self, key: str, now: float) -> bool:
        off = self._state(key).off_since
        return off is None or now - off >= MIN_OFF

    def _adjust(
        self,
        now: float,
        demand: int,
        by_key: Mapping[str, DistSet],
        waiting: list[DistSet],
        direction: int,
        immediate: bool,
    ) -> None:
        """§4.4 add / remove and §4.3 swap; at most one change."""
        capacity = sum(by_key[k].limit(direction) for k in self.active)
        candidate = next((s for s in waiting if self._rested(s.key, now)), None)
        if self.all_active and self._adjust_all(now, demand, by_key, candidate, direction):
            return
        # Add.
        if candidate is not None and demand > ADD_FAST_SHARE * capacity:
            self._add_fast_since = self._add_fast_since if self._add_fast_since is not None else now
        else:
            self._add_fast_since = None
        if candidate is not None and demand > ADD_SHARE * capacity:
            self._add_since = self._add_since if self._add_since is not None else now
        else:
            self._add_since = None
        if candidate is not None:
            fast = self._add_fast_since is not None and now - self._add_fast_since >= ADD_FAST_AFTER
            slow = self._add_since is not None and now - self._add_since >= ADD_AFTER
            if (immediate and demand > ADD_SHARE * capacity) or fast or slow:
                self.counts["added_fast" if fast and not slow and not immediate else "added"] += 1
                self._start(candidate.key, now)
                self._remove_since = None
                return
        # Remove the last in the ranking when the others can do it at 60 %.
        if len(self.active) > 1 and not self.all_active:
            order = [k for k in self._rank_keys(by_key, direction) if k in self.active]
            if self._follow:
                # Shadow mode: keep the sets the other controller runs; remove one of ZEPHYR's own first.
                order = [k for k in order if k in self._last_real] + [k for k in order if k not in self._last_real]
            last = order[-1]
            rest = capacity - by_key[last].limit(direction)
            on = self._state(last).on_since
            if demand <= REMOVE_SHARE * rest:
                self._remove_since = self._remove_since if self._remove_since is not None else now
                if now - self._remove_since >= REMOVE_AFTER and (on is None or now - on >= MIN_ON):
                    self._stop(last, now)
                    self.counts["removed"] += 1
                    self._remove_since = None
                    return
            else:
                self._remove_since = None
        # Swap (§4.3): a waiting set ≥ 5 points better than the worst active one; with a preferred
        # set, the preference first: it takes over, and nothing swaps it away on the SOC.
        if candidate is not None and self._swap_out is None:
            order = [k for k in self._rank_keys(by_key, direction) if k in self.active]
            worst = by_key[order[-1]]
            sign = 1 if direction < 0 else -1
            better = (candidate.soc - worst.soc) * sign
            more_kwh = (candidate.soc * candidate.capacity_kwh - worst.soc * worst.capacity_kwh) / 100 * sign
            on = self._state(worst.key).on_since
            cand_first, worst_first = self._prefers(candidate, direction), self._prefers(worst, direction)
            # The preferred set back in, never the other way round; between equals the SOC decides.
            soc_swap = better >= SWAP_SOC and more_kwh >= self.swap_kwh
            wanted = cand_first if cand_first != worst_first else soc_swap
            if wanted and (on is None or now - on >= MIN_ON):
                if self._follow:
                    # Shadow mode: the other controller chooses the sets; count what ZEPHYR would do.
                    pair = (worst.key, candidate.key)
                    if pair != self._would_pair:
                        self._would_pair = pair
                        self.counts["would_swap"] += 1
                        entry = {"at": now, "from": worst.key, "to": candidate.key, "soc_from": worst.soc, "soc_to": candidate.soc}
                        self.would_swap = [*self.would_swap, entry][-20:]
                    return
                self._swap_out = worst.key
                self._start(candidate.key, now)
                return
            self._would_pair = None

    def _adjust_all(self, now: float, demand: int, by_key: Mapping[str, DistSet], candidate: DistSet | None, direction: int) -> bool:
        """*All sets active*: as many sets as each get at least the minimum share; True when it changed one."""
        least = max(1.0, self.min_share[0] if direction < 0 else self.min_share[1])
        n = len(self.active)
        if candidate is not None and demand >= (n + 1) * least:
            if self._last_add is None or now - self._last_add >= FAST_STAGGER:
                self.counts["added"] += 1
                self._start(candidate.key, now)
                self._remove_since = None
                return True
            return False
        if n > 1 and demand < n * least:
            order = [k for k in self._rank_keys(by_key, direction) if k in self.active]
            last = order[-1]
            on = self._state(last).on_since
            self._remove_since = self._remove_since if self._remove_since is not None else now
            if now - self._remove_since >= REMOVE_AFTER and (on is None or now - on >= MIN_ON):
                self._stop(last, now)
                self.counts["removed"] += 1
                self._remove_since = None
                return True
            return False
        self._remove_since = None
        return False

    def _rank_keys(self, by_key: Mapping[str, DistSet], direction: int) -> list[str]:
        return [s.key for s in self._rank(list(by_key.values()), direction)]

    def _share(self, demand: int, direction: int, active: Sequence[DistSet], now: float) -> dict[str, int]:
        """§4.7: watts per active set (positive)."""
        shares: dict[str, float] = {s.key: 0.0 for s in active}
        if not active or demand <= 0:
            return {k: 0 for k in shares}
        rest = float(demand)
        if direction < 0:
            for s in active:
                through = min(s.pv, s.limit(direction), rest)
                if through > 0:
                    shares[s.key] += through
                    rest -= through
        least = self.min_share[0] if direction < 0 else self.min_share[1]
        first = next((s for s in active if self._prefers(s, direction)), None)
        if first is not None and len(active) > 1 and not self.equal_power and not self.all_active:
            # The preferred set first, up to its limit; the others at least their minimum (one that
            # just started needs a share to count as started).
            others = [s for s in active if s.key != first.key]
            keep = sum(min(least, s.limit(direction) - shares[s.key]) for s in others)
            take = max(0.0, min(first.limit(direction) - shares[first.key], rest - keep))
            shares[first.key] += take
            rest -= take
            active = others
        total_c = sum(s.capacity_kwh for s in active) or float(len(active))
        avg = sum(s.soc * (s.capacity_kwh or 1.0) for s in active) / total_c
        weights: dict[str, float] = {}
        for s in active:
            c = s.capacity_kwh or 1.0
            pull = BALANCE_K * (s.soc - avg) / 100
            w = c * max(0.0, 1 + pull if direction < 0 else 1 - pull)
            weights[s.key] = 1.0 if self.equal_power else w
        free = {s.key: s for s in active}
        while rest > 0.5 and free:
            total_w = sum(weights[k] for k in free) or float(len(free))
            capped: list[str] = []
            handed = 0.0
            for key, s in list(free.items()):
                part = rest * (weights[key] / total_w if total_w else 1 / len(free))
                room = s.limit(direction) - shares[key]
                give = min(part, max(0.0, room))
                shares[key] += give
                handed += give
                if room - give <= 0.5:
                    capped.append(key)
            rest -= handed
            for key in capped:
                free.pop(key, None)
            if handed <= 0.5:
                break
        active = [*([] if first is None or first in active else [first]), *active]
        # Minimum share (§4.7): under min_power, unless it is all there is or own solar passes through.
        if len(active) > 1:
            for s in sorted(active, key=lambda x: shares[x.key]):
                if 0 < shares[s.key] < least and not (direction < 0 and s.pv > 0):
                    others = [o for o in active if o.key != s.key and shares[o.key] > 0]
                    room = sum(o.limit(direction) - shares[o.key] for o in others)
                    if others and room >= shares[s.key]:
                        moved = shares[s.key]
                        shares[s.key] = 0.0
                        for o in others:
                            take = min(moved, o.limit(direction) - shares[o.key])
                            shares[o.key] += take
                            moved -= take
                            if moved <= 0:
                                break
        # Up to half a watt short of the grid step (the share loop stops there) still rounds to it.
        out = {k: int((v + 0.5) // ROUND_W * ROUND_W) for k, v in shares.items()}
        diff = int((min(demand, sum(shares.values())) + 0.5) // ROUND_W * ROUND_W) - sum(out.values())
        if diff > 0 and active:
            first = next((s for s in active if out[s.key] + diff <= s.limit(direction)), None)
            if first is not None:
                out[first.key] += diff
        return out

    def _cover(self, shares: dict[str, int], direction: int, by_key: Mapping[str, DistSet], cap: float | None = None) -> None:
        """§4.6: while a set starts, the started sets go up to their maximum to cover its share.

        Only what the starting set does not do yet (M7c, group fuse S9): covering its whole share
        while it already ramped up put the sets together above the target, and above the group."""
        missing = sum(
            max(0, shares[k] - int(max(0.0, by_key[k].power * direction)) // ROUND_W * ROUND_W)
            for k in shares
            if self._state(k).start_at is not None and k in by_key
        )
        if cap is not None:
            # The sets' group (B16): the setpoints together never above it, also while covering.
            missing = min(missing, max(0, int(cap) // ROUND_W * ROUND_W - sum(shares.values())))
        for key in shares:
            if self._state(key).start_at is not None or missing <= 0:
                continue
            room = int(by_key[key].limit(direction) // ROUND_W * ROUND_W) - shares[key]
            take = min(room, missing)
            if take > 0:
                shares[key] += take
                missing -= take

    def _result(
        self, setpoints: dict[str, int], sets: Sequence[DistSet], transition: bool, target: int = 0, adopted: tuple[str, ...] = ()
    ) -> DistResult:
        out = {s.key: setpoints.get(s.key, 0) for s in sets}
        problem = self._check(out, sets, target, transition)
        if problem is not None:
            self.counts["violations"] += 1
            self.last_violation = problem
        return DistResult(out, transition, tuple(self.active), adopted)

    def _check(self, out: Mapping[str, int], sets: Sequence[DistSet], target: int, transition: bool) -> str | None:
        """§4.2 invariants. Rule 2 has room for the cover during a start-up (§4.6)."""
        direction = (target > 0) - (target < 0)
        by_key = {s.key: s for s in sets}
        for key, sp in out.items():
            if sp and direction and (sp > 0) != (direction > 0):
                return "against"
            if sp and abs(sp) > by_key[key].limit(1 if sp > 0 else -1) + ROUND_W:
                return "over_max"
        if not transition and sum(abs(v) for v in out.values()) > abs(target) + ROUND_W:
            return "over_target"
        return None

    def diagnostics(self, now: float) -> dict[str, Any]:
        return {
            "active": list(self.active),
            "direction": self.direction,
            "counts": dict(self.counts),
            "transition_wh": round(self.transition_wh, 1),
            "last_violation": self.last_violation,
            "takeover": None if self.takeover is None else {**self.takeover, "ago_s": round(now - self.takeover["at"])},
            "would_swap": [{**w, "ago_s": round(now - w["at"])} for w in self.would_swap],
            "sets": {
                key: {
                    "starts_1h": len([t for t in s.starts if now - t < 3600]),
                    "start_times_s": list(s.start_times),
                    "failed_starts": s.failed,
                    "blocked_s": max(0, round(s.blocked_until - now)),
                    "learned_start_s": self.learned_start(key),
                    "start_timeout_s": {"cold_s": self.start_timeout(key, True), "awake_s": self.start_timeout(key, False)},
                    "failed_1h": sum(1 for t in s.failed_at if now - t < 3600),
                    "preferred": self.preferred is not None and key in self._by_key and self._by_key[key].number == self.preferred,
                }
                for key, s in self._states.items()
            },
            **self.preferred_view(list(self._by_key.values())),
        }
