"""A load the battery may not feed (B41, SPEC-airco): its power from an energy counter.

Many devices (an air conditioner via its cloud integration) only offer a coarse energy
counter: steps of e.g. 0.25 kWh every 8-9 minutes. From that ZEPHYR estimates the power:

- on a new step: step size / time since the previous step;
- between steps the power is at most step size / time since the last step, so a stopped
  device fades out by itself;
- a climate entity, if there is one, says at once whether the device runs in a mode the
  battery may not feed (``hvac_mode``) and whether it is running at all (``hvac_action``).
  On a start the estimate begins with the power of the previous run.
- a power meter (W) or a current meter (A × voltage × power factor) gives the power *now*
  instead of the estimate (OPDRACHT-meerdere-aircos §1a). A current meter only reports on a
  change, so an old value stays valid; ``unknown`` is bridged for 5 minutes. The power factor
  starts at 0.95 and is learned from the counter (kWh ÷ ∫ U·I dt between two counter steps),
  bounded 0.6–1.0. The kWh for the cost log always come from the counter.

Pure Python, no Home Assistant.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Collection, Iterable, Mapping
from typing import Any

MAX_POWER = 4000.0
"""W: no estimate above this (a counter that jumps after a gap)."""
MIN_STEP_INTERVAL = 30.0
"""s: steps closer together than this are counter noise (or a restart), not a measurement."""
IDLE_ACTIONS = frozenset({"idle", "off"})
METER_HOLD = 300.0
"""s: a meter that went ``unknown``/``unavailable`` keeps its last value this long."""
VOLTS = 230.0
"""V without a voltage meter (or with one that is away)."""
PF_START, PF_MIN, PF_MAX = 0.95, 0.6, 1.0
PF_ALPHA = 0.2
"""Weight of a new counter step in the learned power factor."""
PF_MIN_KWH = 0.05
"""∫ U·I dt (kVAh) between two counter steps below this teaches nothing (too short)."""
OVER_COUNT = 3
"""Counter steps in a row where the current meter saw less than the counter: it may measure more."""


class ExcludedLoad:
    """Estimated power (W) of one load the battery may not feed."""

    __slots__ = (
        "_action",
        "_climates",
        "_energy_total",
        "_interval_sum",
        "_kwh",
        "_last_run_power",
        "_measured_total",
        "_meter",
        "_meter_kind",
        "_meter_lost",
        "_mode",
        "_over",
        "_power",
        "_step_at",
        "_step_kwh",
        "_steps",
        "_va_at",
        "_va_kwh",
        "_volts",
        "_volts_lost",
        "blocked_modes",
        "has_climate",
        "modes_by_source",
        "power_factor",
    )

    def __init__(
        self,
        blocked_modes: Collection[str] = ("heat",),
        has_climate: bool = False,
        modes_by_source: Mapping[str, Collection[str]] | None = None,
    ) -> None:
        self.modes_by_source = {k: frozenset(v) for k, v in (modes_by_source or {}).items()}
        """OPDRACHT-airco-standen: per climate (air conditioner id) its own modes; a shared meter runs
        excluded while one of its members runs in one of its own modes."""
        self.blocked_modes = frozenset(blocked_modes) | frozenset().union(*self.modes_by_source.values())
        """All modes that block (for the panel and the diagnostics)."""
        self.has_climate = has_climate
        self._mode: str | None = None
        self._action: str | None = None
        self._climates: dict[str, tuple[str | None, str | None]] = {}
        """Per climate entity of the meter group: its mode and action (OPDRACHT-airco-gedeelde-meter §2)."""
        self._kwh: float | None = None
        self._step_at: float | None = None
        self._step_kwh = 0.0
        self._power = 0.0
        self._last_run_power = 0.0
        self._steps = 0
        self._interval_sum = 0.0
        self._energy_total = 0.0
        self._measured_total = 0.0
        self._meter_kind: str | None = None
        self._meter: float | None = None
        self._meter_lost: float | None = None
        self._volts: float | None = None
        self._volts_lost: float | None = None
        self.power_factor = PF_START
        self._va_kwh = 0.0
        self._va_at: float | None = None
        self._over = 0

    # --- inputs -----------------------------------------------------------

    def observe_counter(self, kwh: float, now: float) -> None:
        """A counter reading (kWh, total increasing). Equal readings are no new step."""
        self._integrate(now)
        if self._kwh is None or kwh < self._kwh:
            self._kwh, self._step_at = kwh, now  # first reading or a reset counter: reference only
            self._va_kwh = 0.0
            return
        delta = kwh - self._kwh
        if delta <= 0:
            return
        self._measured_total += delta  # everything the meter counted, in any mode (OPDRACHT-airco-gemeten-verbruik)
        if self.active():
            self._energy_total += delta  # kWh the battery did not feed (for the cost log)
        assert self._step_at is not None
        dt = now - self._step_at
        self._kwh, self._step_at = kwh, now
        if dt < MIN_STEP_INTERVAL:
            return
        self._learn_power_factor(delta)
        self._step_kwh = delta
        self._power = min(MAX_POWER, delta * 3_600_000 / dt)
        self._last_run_power = self._power
        self._steps += 1
        self._interval_sum += dt

    def observe_climate(self, mode: str | None, action: str | None, now: float, source: str = "") -> None:
        """The climate entity's ``hvac_mode`` (state) and ``hvac_action`` (attribute, may be None).

        ``source``: which climate of a shared meter (multi-split). The meter runs excluded while
        at least one of them runs in a blocked mode; start = the first, stop = the last."""
        self._integrate(now)
        was = self._running_blocked()
        self._mode, self._action = mode, action
        self._climates[source] = (mode, action)
        now_running = self._running_blocked()
        if now_running and not was:
            # Start: measure the next step from now (not from the idle time before), and begin
            # with the power of the previous run.
            self._step_at = now
            self._power = self._last_run_power
            self._step_kwh = 0.0
        elif was and not now_running:
            self._power = 0.0

    def set_meter(self, kind: str | None) -> None:
        """``power``, ``current`` or None (no meter, or a unit ZEPHYR does not know)."""
        if kind != self._meter_kind:
            self._meter_kind, self._meter, self._meter_lost, self._va_kwh = kind, None, None, 0.0

    def observe_meter(self, value: float | None, now: float) -> None:
        """W (power meter) or A (current meter); None for ``unknown``/``unavailable``."""
        self._integrate(now)
        if value is None:
            if self._meter_lost is None:
                self._meter_lost = now
            return
        self._meter, self._meter_lost = max(value, 0.0), None

    def observe_voltage(self, volts: float | None, now: float) -> None:
        self._integrate(now)
        if volts is None or volts <= 0:
            if self._volts_lost is None:
                self._volts_lost = now
            return
        self._volts, self._volts_lost = volts, None

    def _integrate(self, now: float) -> None:
        if self._meter_kind == "current" and self._va_at is not None and self.active():
            amps = self._valid(self._meter, self._meter_lost, now)
            if amps is not None:
                self._va_kwh += amps * self._voltage(now) * max(now - self._va_at, 0.0) / 3_600_000
        self._va_at = now

    def _learn_power_factor(self, delta: float) -> None:
        if self._meter_kind != "current":
            return
        measured, self._va_kwh = self._va_kwh, 0.0
        if measured < PF_MIN_KWH or not self.active():
            return
        ratio = delta / measured
        self._over = self._over + 1 if ratio > PF_MAX else 0
        learned = self.power_factor + PF_ALPHA * (ratio - self.power_factor)
        self.power_factor = round(min(max(learned, PF_MIN), PF_MAX), 4)

    @staticmethod
    def _valid(value: float | None, lost: float | None, now: float) -> float | None:
        if value is None or (lost is not None and now - lost > METER_HOLD):
            return None
        return value

    def _voltage(self, now: float) -> float:
        return self._valid(self._volts, self._volts_lost, now) or VOLTS

    def measured_power(self, now: float) -> float | None:
        """W from the meter (power, or current × voltage × power factor); None without one."""
        value = self._valid(self._meter, self._meter_lost, now)
        if value is None or self._meter_kind is None:
            return None
        if self._meter_kind == "current":
            return value * self._voltage(now) * self.power_factor
        return value

    # --- output -----------------------------------------------------------

    def active(self) -> bool:
        """The load runs in a mode the battery may not feed (without a climate entity: always)."""
        return not self.has_climate or self._running_blocked()

    def power(self, now: float) -> float:
        """Estimated power (W) the battery must not deliver for; 0 when not active."""
        if not self.active():
            return 0.0
        return self.used_power(now)

    def used_power(self, now: float) -> float:
        """What the air conditioner uses now (W), in any mode: the meter, else the counter's steps.

        OPDRACHT-airco-gemeten-verbruik: the use is not the same as the part the battery may not feed.
        Every climate off: 0 W, whatever the meter says. Indoor units on one outdoor unit can each
        report the outdoor unit's current, so a unit that is off would show the other's power (6-12)."""
        if self.has_climate and self._climates and all(mode == "off" for mode, _ in self._climates.values()):
            return 0.0
        measured = self.measured_power(now)
        if measured is not None:
            return min(measured, MAX_POWER)
        if self._step_at is None:
            return 0.0
        elapsed = now - self._step_at
        power = self._power
        if self._step_kwh > 0 and elapsed > 0:
            power = min(power, self._step_kwh * 3_600_000 / elapsed)
        return max(0.0, power)

    @property
    def energy_total(self) -> float:
        """kWh counted while the load was excluded, since the start (the cost log takes differences)."""
        return self._energy_total

    @property
    def measured_total(self) -> float:
        """kWh the counter counted since the start, in any mode."""
        return self._measured_total

    def diagnostics(self, now: float) -> dict[str, object]:
        return {
            "blocked_modes": sorted(self.blocked_modes),
            "has_climate": self.has_climate,
            "mode": self._mode,
            "action": self._action,
            "active": self.active(),
            "power_w": round(self.power(now)),
            "energy_total_kwh": round(self._energy_total, 3),
            "measured_total_kwh": round(self._measured_total, 3),
            "used_w": round(self.used_power(now)),
            "last_step_kwh": self._step_kwh,
            "last_run_power_w": round(self._last_run_power),
            "mean_step_interval_s": round(self._interval_sum / self._steps) if self._steps else None,
            "seconds_since_step": None if self._step_at is None else round(now - self._step_at),
            "power_source": self.power_source(now),
            "meter_kind": self._meter_kind,
            "meter_value": None if self._meter is None else round(self._meter, 3),
            "meter_lost_s": None if self._meter_lost is None else round(now - self._meter_lost),
            "volts": round(self._voltage(now), 1) if self._meter_kind == "current" else None,
            "power_factor": self.power_factor if self._meter_kind == "current" else None,
            "meter_measures_more": self._over >= OVER_COUNT,
        }

    def power_source(self, now: float) -> str:
        """``power`` (W meter), ``current`` (A meter) or ``counter`` (estimate from the counter)."""
        return self._meter_kind if self._meter_kind and self.measured_power(now) is not None else "counter"

    def _running_blocked(self) -> bool:
        return any(
            mode is not None and mode in self.modes_by_source.get(source, self.blocked_modes) and action not in IDLE_ACTIONS
            for source, (mode, action) in self._climates.items()
        )


class ExcludedLoads:
    """All air conditioners the battery may not feed, by id (OPDRACHT-meerdere-aircos §3).

    The controller and the planner see the sum; an air conditioner with a problem (counter
    away) only drops out itself."""

    __slots__ = ("loads", "power_groups")

    def __init__(self, loads: Iterable[tuple[str, ExcludedLoad]]) -> None:
        self.loads: dict[str, ExcludedLoad] = dict(loads)
        self.power_groups: list[list[ExcludedLoad]] = []
        """OPDRACHT-airco-buitenunit-stroom: loads whose meters report one outdoor unit (each the
        whole unit's power); their power counts once, their kWh stay per counter."""
        """By air conditioner id. Air conditioners that share a meter (multi-split) share one load:
        the sums below count it once (OPDRACHT-airco-gedeelde-meter)."""

    def unique(self) -> list[ExcludedLoad]:
        seen: dict[int, ExcludedLoad] = {}
        for load in self.loads.values():
            seen.setdefault(id(load), load)
        return list(seen.values())

    def set_power_groups(self, groups: Iterable[Iterable[str]]) -> None:
        """Ids of air conditioners per outdoor unit (from ``aircos.PowerShare``)."""
        out = []
        for ids in groups:
            loads: dict[int, ExcludedLoad] = {}
            for key in ids:
                if key in self.loads:
                    loads.setdefault(id(self.loads[key]), self.loads[key])
            if len(loads) > 1:
                out.append(list(loads.values()))
        self.power_groups = out

    def _per_unit(self) -> list[list[ExcludedLoad]]:
        """The unique loads, those on one outdoor unit together."""
        grouped = {id(load) for group in self.power_groups for load in group}
        return [*self.power_groups, *([load] for load in self.unique() if id(load) not in grouped)]

    def power(self, now: float) -> float:
        """W the battery may not feed; an outdoor unit once: its power when any of its units runs in
        a blocked mode (each meter reports the whole unit, an idle unit 0 W)."""
        total = 0.0
        for group in self._per_unit():
            if any(load.active() for load in group):
                total += max(load.used_power(now) for load in group)
        return total

    def active(self) -> bool:
        return any(load.active() for load in self.unique())

    @property
    def energy_total(self) -> float:
        return sum(load.energy_total for load in self.unique())

    def energy_by_id(self) -> dict[str, float]:
        """Per air conditioner; those that share a meter get the same value (do not add them up)."""
        return {key: load.energy_total for key, load in self.loads.items()}

    def measured_by_id(self) -> dict[str, float]:
        """Counted kWh per air conditioner in any mode; a shared meter gives its members the same value."""
        return {key: load.measured_total for key, load in self.loads.items()}

    def used_power(self, now: float) -> float:
        """Measured use of all air conditioners (W), each meter once, an outdoor unit once."""
        return sum(max(load.used_power(now) for load in group) for group in self._per_unit())

    @property
    def first(self) -> ExcludedLoad:
        return next(iter(self.loads.values()))


def exclusion_for_controller(excluded: float, grid: float, battery: float) -> float:
    """How much of the excluded load to take out of the P1 for the controller (W).

    ``grid``: P1 (+ import), ``battery``: battery power (+ charging). The house demand is
    ``grid - battery``. Only the part of the load that the battery would otherwise deliver
    for counts: never more than that demand, never below 0, so a surplus (charging from
    solar) is not changed and the controller never charges from the grid for it.
    """
    demand = grid - battery
    return max(0.0, min(excluded, demand))


ALIGN_ON_W = 50.0
"""Above this the excluded meter shows a start (OPDRACHT-niet-uit-accu-sync-met-p1)."""
ALIGN_ESTIMATE_AFTER = 3.0
"""The P1 shows the start but the meter not yet: after this long take the P1's jump."""
ALIGN_HOLD_MAX = 60.0
"""The meter shows the stop but the P1 not yet: hold the exclusion at most this long."""
ALIGN_MAX_W = 4000.0
ALIGN_BASE_WINDOW = 20.0
"""The base is the lowest house demand of this many seconds before the start: the P1 may show the
appliance before the meter does (and a P1 report can come before the step with the meter)."""
ALIGN_SETTLE = 30.0
"""After this long in a run, meter and P1 agree: the meter as before, and the base follows the
house (demand − meter), so the stop is judged against the house of now (an air conditioner
runs for hours while the rest of the house changes)."""


class ExclusionAligner:
    """The excluded load lined up with what the P1 shows (OPDRACHT-niet-uit-accu-sync-met-p1).

    A plug or cloud meter and the P1 do not step at the same moment: at a start the meter lags
    (or shows odd values in between), at a stop it leads. Taking the meter out of the P1 as is
    gave a dip or a peak the size of the appliance (a boiling-water tap: −660 W "surplus" at the
    start, 1 644 W into the grid at the stop). So the exclusion follows the house demand
    (P1 − battery) against the demand just before the start:

    * start (meter above ``ALIGN_ON_W``): at most ``min(meter, demand − base)``; after
      ``ALIGN_ESTIMATE_AFTER`` s with the P1 ahead, the P1's jump, capped by the learned power;
    * stop (meter back): held while the demand is still above half of it, at most ``ALIGN_HOLD_MAX``;
    * below ``ALIGN_ON_W`` (a standby): the meter as before, never more than the demand.

    For several appliances at once on the sum: rough, but without a dip or a peak.
    """

    def __init__(self) -> None:
        self.base = 0.0
        self.has_base = False
        self._seen: deque[tuple[float, float]] = deque()
        """(time, house demand without the load) while no run: for the base at a start."""
        """A demand seen without the load (meter below ``ALIGN_ON_W``): without one (the load
        was on already when ZEPHYR started) the run counts as settled at once."""
        self.active = False
        self.started_at = 0.0
        self.stop_since: float | None = None
        self.value = 0.0
        self.peak = 0.0
        self.learned: float | None = None
        self.meter_on_at: float | None = None
        self.p1_on_at: float | None = None
        self.meter_off_at: float | None = None
        self.events: list[dict[str, Any]] = []
        """``excluded_start`` / ``excluded_stop`` for the log: the base and the lag meter ↔ P1."""

    def update(self, now: float, meter: float, demand: float) -> float:
        """The exclusion (W) for the controller. ``meter``: the excluded meter(s), ``demand``: P1 − battery."""
        meter = max(meter, 0.0)
        if not self.active:
            if meter <= ALIGN_ON_W:
                self.value = max(0.0, min(meter, demand))
                self._seen.append((now, demand - self.value))
                while self._seen and now - self._seen[0][0] > ALIGN_BASE_WINDOW:
                    self._seen.popleft()
                self.base = min(v for _, v in self._seen)
                self.has_base = True
                return self.value
            self.active, self.started_at, self.peak = True, now if self.has_base else now - ALIGN_SETTLE, 0.0
            self.meter_on_at, self.p1_on_at, self.stop_since, self.meter_off_at = now, None, None, None
        jump = max(0.0, demand - self.base)
        if self.p1_on_at is None and jump > ALIGN_ON_W:
            self.p1_on_at = now
            self.events.append(
                {
                    "event": "excluded_start",
                    "base": round(self.base),
                    "meter": round(meter),
                    "p1_jump": round(jump),
                    "lag_s": round(now - (self.meter_on_at or now), 1),
                }
            )
        if meter > ALIGN_ON_W:
            self.stop_since = None
            self.peak = max(self.peak, meter)
            if now - self.started_at >= ALIGN_SETTLE:
                self.value = max(0.0, min(meter, demand))
                self.base = demand - self.value
                self._seen.clear()
                return self.value
            cap = meter
            if now - self.started_at >= ALIGN_ESTIMATE_AFTER and jump > meter:
                cap = min(jump, self.learned if self.learned is not None else ALIGN_MAX_W)
            self.value = min(cap, jump)
            return self.value
        if self.stop_since is None:
            self.stop_since = self.meter_off_at = now
        if jump > self.value / 2 and now - self.stop_since < ALIGN_HOLD_MAX:
            self.value = min(self.value, jump)
            return self.value
        self.events.append(
            {
                "event": "excluded_stop",
                "base": round(self.base),
                "held_s": round(now - self.stop_since, 1),
                "peak": round(self.peak),
            }
        )
        if self.peak > ALIGN_ON_W:
            self.learned = self.peak
        self.active = False
        self.value = max(0.0, min(meter, demand))
        self.base = demand - self.value
        self._seen.clear()
        self._seen.append((now, self.base))
        return self.value

    def at_edge(self, now: float) -> bool:
        """At a start (before it settled) or a stop being held: meter and P1 may disagree."""
        return self.active and (self.stop_since is not None or now - self.started_at < ALIGN_SETTLE)

    def take_events(self) -> list[dict[str, Any]]:
        events, self.events = self.events, []
        return events
