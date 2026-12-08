"""Planned appliances in Home Assistant (B36, SPEC-geplande-verbruikers).

Each appliance is a subentry (name, kind, optional smart-plug power sensor, standard window).
ZEPHYR learns its profile from the plug (recorder history at start, then live), keeps the
announced runs in a store, gives them to the planner, and shows the advised start.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_APPLIANCE_AFTER_WASH,
    CONF_APPLIANCE_FROM,
    CONF_APPLIANCE_KIND,
    CONF_APPLIANCE_NAME,
    CONF_APPLIANCE_PARTS,
    CONF_APPLIANCE_POWER,
    CONF_APPLIANCE_UNTIL,
    DOMAIN,
    EVENT_APPLIANCE_PLAN_CHANGED,
    EVENT_APPLIANCE_START,
    LOGGER,
    SUBENTRY_APPLIANCE,
)
from .core.appliances import (
    CONFIRM_S,
    DAYPARTS,
    DRYERS,
    HEATING_W,
    OTHER,
    PARTS_HORIZON,
    RUNS_KEPT,
    WAIT_MIN_S,
    WAIT_MIN_W,
    WASHER,
    PlannedRun,
    Run,
    RunMeter,
    base_power,
    default_profile,
    detect_runs,
    due_starts,
    hourly_energy,
    judge_run,
    learned_profile,
    merge_runs,
    parts_from_window,
    run_threshold,
    standard_window,
    starting,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry, ConfigSubentry

STORAGE_VERSION = 1
HISTORY_DAYS = 10
RUNNING_W = 5.0
OFF_S = 5 * 60.0
"""A run ends after this long below the threshold (as the run detection): a pause in a programme is no end."""
BASE_LOAD_AFTER = timedelta(days=7)
"""An appliance of kind *other* without a run after this long is base load (§4.2.4)."""


NO_PLUG_SHARE = 0.5
"""Share of a planned run without a plug that the planner adds on top of the house profile."""


class Appliance:
    """One configured appliance."""

    def __init__(self, subentry: ConfigSubentry) -> None:
        data = subentry.data
        self.id = subentry.subentry_id
        self.name: str = data.get(CONF_APPLIANCE_NAME) or subentry.title
        self.kind: str = data.get(CONF_APPLIANCE_KIND, OTHER)
        self.power_entity: str | None = data.get(CONF_APPLIANCE_POWER) or None
        self.window_from: str = data.get(CONF_APPLIANCE_FROM) or ""
        self.window_until: str = data.get(CONF_APPLIANCE_UNTIL) or "20:00"
        self.parts: list[str] = [p for p in data.get(CONF_APPLIANCE_PARTS) or [] if p in DAYPARTS]
        """Parts of the day a run may lie in (29-11); empty: the old window from–until."""
        self.after_washer: bool = bool(data.get(CONF_APPLIANCE_AFTER_WASH, False))
        """Dryer: planned along, once after the last wash, whenever the washing machine is planned."""
        self.runs: list[Run] = []
        self.samples: list[tuple[datetime, float]] = []
        self.power_w: float | None = None
        self.power_since: datetime | None = None
        self.meter = RunMeter()
        """Counts the plug's energy only in real runs (not the pulses of a tap on the same plug)."""
        self.base_w = 0.0
        """The plug's base (10th percentile over time); a run is above base + 5 W (§4.2.2)."""
        self.since: datetime | None = None
        """When ZEPHYR first saw this appliance (for *base load* after 7 days)."""
        self.above_since: datetime | None = None
        self.below_since: datetime | None = None
        self.low_since: datetime | None = None
        """Since when the plug draws a little (2 W up to the threshold): waiting for a delayed start."""
        self.confirmed = False
        """In a run: above the threshold for ``CONFIRM_S`` or once at ``HEATING_W``; ends after 5
        minutes below it (a pause in a programme is no end)."""

    def window(self, now: datetime) -> tuple[datetime, datetime]:
        """Where a run planned with the button may lie: the next 24 hours within the chosen
        parts of the day, or the old window from–until."""
        if self.parts:
            return now, now + PARTS_HORIZON
        return standard_window(now, self.window_from, self.window_until)

    @property
    def threshold(self) -> float:
        return run_threshold(self.kind, self.base_w)

    def observe(self, watts: float, when: datetime) -> None:
        """A new plug reading (OPDRACHT-apparaat-uitgestelde-start): above the threshold, below
        it, or a little (a display waiting for a delayed start)."""
        if watts > self.threshold:
            self.above_since = self.above_since or when
            self.below_since = self.low_since = None
            if watts >= HEATING_W:
                self.confirmed = True
        else:
            self.above_since = None
            self.below_since = self.below_since or when
            self.low_since = (self.low_since or when) if watts >= WAIT_MIN_W else None

    def running_at(self, now: datetime) -> bool | None:
        if self.power_entity is None or self.power_w is None:
            return None
        if self.above_since is not None and (now - self.above_since).total_seconds() >= CONFIRM_S:
            self.confirmed = True
        if self.confirmed and self.below_since is not None and (now - self.below_since).total_seconds() > OFF_S:
            self.confirmed = False
        return self.confirmed

    @property
    def running(self) -> bool | None:
        return self.running_at(dt_util.utcnow())

    def waiting_at(self, now: datetime, planned: bool) -> bool:
        """Waiting for a delayed start: a run planned, not running, 2 W up to the threshold for 10 min."""
        return planned and not self.running_at(now) and self.low_since is not None and (now - self.low_since).total_seconds() >= WAIT_MIN_S

    @property
    def counted_runs(self) -> int:
        return sum(1 for r in self.runs if r.counted)

    def base_load(self, now: datetime) -> bool:
        """Kind *other*, always on and no run in 7 days: it is part of the house's base use (§4.2.4)."""
        return (
            self.kind == OTHER
            and self.power_entity is not None
            and self.counted_runs == 0
            and self.since is not None
            and now - self.since >= BASE_LOAD_AFTER
            and (self.power_w or 0.0) > RUNNING_W
        )

    def set_base(self, samples: list[tuple[datetime, float]]) -> None:
        self.base_w = base_power(samples)
        self.meter.on_w = self.threshold

    def profile(self) -> list[float]:
        return learned_profile(self.runs[-RUNS_KEPT:]) or default_profile(self.kind)

    @property
    def profile_source(self) -> str:
        return "learned" if learned_profile(self.runs[-RUNS_KEPT:]) else "default"


class ApplianceManager:
    """Appliances, their learned runs and the planned runs of one ZEPHYR entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry[Any]) -> None:
        self.hass = hass
        self.entry = entry
        self.appliances: dict[str, Appliance] = {
            s.subentry_id: Appliance(s) for s in entry.subentries.values() if s.subentry_type == SUBENTRY_APPLIANCE
        }
        self.planned: list[PlannedRun] = []
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.appliances")
        self._listeners: list[Callable[[], None]] = []
        self._on_change: Callable[[], None] | None = None
        self.revision = 0
        self._energy_kwh = 0.0
        self._history: asyncio.Task[None] | None = None
        self._starting: set[str] = set()
        self._running: dict[str, bool | None] = {}
        self._scanned: dict[str, str] = {}
        """Per appliance the plug whose recorder history was read (OPDRACHT-snelle-opstart §3)."""
        self._fired: dict[str, tuple[Any, ...]] = {}
        """Per appliance what the last ``zephyr_appliance_plan_changed`` said."""
        """Goes up with every change, so the panel knows when to fetch again."""

    # --- start, store ------------------------------------------------------------------

    async def async_start(self, on_change: Callable[[], None]) -> Callable[[], None]:
        """Load the store, learn from the recorder, listen to the plugs."""
        self._on_change = on_change
        stored = await self._store.async_load() or {}
        tidied = False
        self.planned = [PlannedRun.from_dict(p) for p in stored.get("planned") or [] if p.get("appliance") in self.appliances]
        for appliance_id, runs in (stored.get("runs") or {}).items():
            if appliance_id in self.appliances:
                appliance = self.appliances[appliance_id]
                # Judged again: runs stored before 0.8.171 were all counted (§4.2.2). Overlapping
                # runs from earlier readings of the history become one (OPDRACHT-herstart-standby §4.2.2).
                loaded = [judge_run(Run.from_dict(r), appliance.kind) for r in runs]
                appliance.runs = merge_runs(loaded, appliance.kind)[-RUNS_KEPT:]
                if len(appliance.runs) < len(loaded[-RUNS_KEPT:]):
                    tidied = True
        now = dt_util.utcnow()
        for appliance_id, since in (stored.get("since") or {}).items():
            if appliance_id in self.appliances:
                self.appliances[appliance_id].since = datetime.fromisoformat(since)
        for appliance in self.appliances.values():
            appliance.since = appliance.since or now
        if tidied:
            self._save()
        # OPDRACHT-snelle-opstart §3: a plug whose history was read before (same entity) is not
        # read again at every reload; its base power is kept with it.
        scanned = stored.get("scanned") or {}
        for appliance_id, base in (stored.get("base") or {}).items():
            known_one = self.appliances.get(appliance_id)
            if known_one is not None and scanned.get(appliance_id) == known_one.power_entity and base is not None:
                known_one.base_w = float(base)
                known_one.meter.on_w = known_one.threshold
        self._scanned = {k: v for k, v in scanned.items() if k in self.appliances}
        unsubs: list[Callable[[], None]] = []
        plugs = [a.power_entity for a in self.appliances.values() if a.power_entity]
        for appliance in self.appliances.values():
            state = self.hass.states.get(appliance.power_entity) if appliance.power_entity else None
            if state is not None and (watts := _watts(state.state)) is not None:
                appliance.power_w, appliance.power_since = watts, dt_util.utcnow()
                appliance.observe(watts, state.last_changed)
        if plugs:
            unsubs.append(async_track_state_change_event(self.hass, plugs, self._plug_changed))
            new = [a for a in self.appliances.values() if a.power_entity and self._scanned.get(a.id) != a.power_entity]
            if new:
                self._history = self.hass.async_create_background_task(self._learn_history(new), "zephyr: appliance history")
        unsubs.append(async_track_time_interval(self.hass, self._tidy, timedelta(minutes=1)))

        def stop() -> None:
            for unsub in unsubs:
                unsub()
            if self._history is not None and not self._history.done():
                self._history.cancel()

        return stop

    async def async_flush(self) -> None:
        """Write now (unload, reload): a save waiting on its delay would be lost, and the next
        start would read the plugs' history again."""
        await self._store.async_save(self._data())

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 5)

    def _data(self) -> dict[str, Any]:
        return {
            "planned": [p.as_dict() for p in self.planned],
            "runs": {a.id: [r.as_dict() for r in a.runs[-RUNS_KEPT:]] for a in self.appliances.values()},
            "since": {a.id: a.since.isoformat() for a in self.appliances.values() if a.since is not None},
            "scanned": dict(self._scanned),
            "base": {a.id: a.base_w for a in self.appliances.values() if a.id in self._scanned},
        }

    def _changed(self, replan: bool = True) -> None:
        self.revision += 1
        self._fire_plan_changed()
        for listener in list(self._listeners):
            listener()
        if replan and self._on_change is not None:
            self._on_change()

    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)

        def remove() -> None:
            self._listeners.remove(listener)

        return remove

    # --- learning ----------------------------------------------------------------------

    async def _learn_history(self, appliances: list[Appliance]) -> None:
        """Runs from the recorder (raw history of the last days), for plugs not read before.

        OPDRACHT-snelle-opstart §3: one recorder job for all plugs, without attributes (plugs that
        report every few seconds give hundreds of thousands of states over 10 days)."""
        try:
            from homeassistant.components.recorder.history import get_significant_states
            from homeassistant.helpers.recorder import get_instance
        except ImportError:  # pragma: no cover - recorder not available
            return
        start = dt_util.utcnow() - timedelta(days=HISTORY_DAYS)
        entities = sorted({a.power_entity for a in appliances if a.power_entity})
        try:
            history = await get_instance(self.hass).async_add_executor_job(
                lambda: get_significant_states(
                    self.hass, start, None, entities, significant_changes_only=False, minimal_response=True, no_attributes=True
                )
            )
        except Exception as err:
            LOGGER.debug("Appliances: no history (%s)", err)
            return
        for appliance in appliances:
            entity = appliance.power_entity
            if not entity:
                continue
            samples: list[tuple[datetime, float]] = []
            for state in history.get(entity, []):
                at, w = _changed_at(state), _watts(_state_of(state))
                if at is not None and w is not None:
                    samples.append((at, w))
            if samples:
                samples.append((dt_util.utcnow(), samples[-1][1]))  # the last state holds until now
                appliance.set_base(samples)
            known = {r.start for r in appliance.runs}
            found = detect_runs(samples, kind=appliance.kind, window_start=start)
            new = [r for r in found if r.start not in known]
            if new:
                appliance.runs = merge_runs(appliance.runs + new, appliance.kind)[-RUNS_KEPT:]
                LOGGER.debug("Appliance %s: %d runs from the recorder", appliance.name, len(new))
            self._scanned[appliance.id] = entity
        self._save()
        self._changed()

    @property
    def history_pending(self) -> bool:
        """The recorder history of a new plug is still being read."""
        return self._history is not None and not self._history.done()

    @callback
    def _plug_changed(self, event: Event[EventStateChangedData]) -> None:
        state = event.data["new_state"]
        if state is None:
            return
        for appliance in self.appliances.values():
            if appliance.power_entity != state.entity_id:
                continue
            watts = _watts(state.state)
            if watts is None:
                return
            was = appliance.running
            self._integrate(appliance, state.last_changed)
            appliance.power_w = watts
            appliance.observe(watts, state.last_changed)
            appliance.samples.append((state.last_changed, watts))
            cutoff = dt_util.utcnow() - timedelta(hours=12)
            appliance.samples = [s for s in appliance.samples if s[0] >= cutoff]
            if was != appliance.running:
                self._changed(replan=False)

    @staticmethod
    def _apart(appliance: Appliance) -> bool:
        """Its use is learned apart from the house (B36): a plug on a dishwasher, washer or dryer.

        Not an appliance of kind *other*: those are often always on (router, fridge, TV), are not
        planned as runs, and their use belongs in the house profile. Taking it out made a tester's
        profile half the real use (OPDRACHT-tweeling-soc-profiel §1.2)."""
        return bool(appliance.power_entity) and appliance.kind != OTHER

    def _integrate(self, appliance: Appliance, until: datetime) -> None:
        if appliance.power_w is not None and appliance.power_since is not None and until > appliance.power_since:
            kwh = appliance.meter.add(appliance.power_since, until, appliance.power_w)
            if self._apart(appliance):
                self._energy_kwh += kwh
        appliance.power_since = until

    async def async_history_ready(self, timeout: float = 30.0) -> None:
        """Wait (bounded) until the runs from the recorder are in, for the planner's first fill."""
        if self._history is not None and not self._history.done():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(asyncio.shield(self._history), timeout)

    def run_energy_per_hour(self) -> dict[datetime, float]:
        """kWh of the known runs (plugs only) per hour in UTC, for the planner's fill from the recorder."""
        return hourly_energy(run for a in self.appliances.values() if self._apart(a) for run in a.runs)

    @property
    def plug_entities(self) -> list[str]:
        """Power sensors of the plugs whose use is left out of the house profile, sorted."""
        return sorted(a.power_entity for a in self.appliances.values() if a.power_entity and self._apart(a))

    def take_energy(self, now: datetime | None = None) -> float:
        """kWh the plugs used since the last call (the planner takes it every closed quarter)."""
        now = now or dt_util.utcnow()
        for appliance in self.appliances.values():
            self._integrate(appliance, now)
        energy, self._energy_kwh = self._energy_kwh, 0.0
        return energy

    @callback
    def _tidy(self, now: datetime) -> None:
        """Close finished runs seen on the plugs; drop planned runs that ran or expired."""
        changed = False
        running_now = {a.id: a.running_at(now) for a in self.appliances.values()}
        if running_now != self._running:
            # Confirmed after 60 s, or ended after 5 min below the threshold: without a new reading.
            self._running = running_now
            self._changed(replan=False)
        for appliance in self.appliances.values():
            if not appliance.samples:
                continue
            series = [*appliance.samples, (now, appliance.power_w or 0.0)]
            appliance.set_base(series)
            finished = [r for r in detect_runs(series, kind=appliance.kind) if r.start not in {x.start for x in appliance.runs}]
            # Only runs that ended (the series continues after them).
            for run in finished:
                if run.start + timedelta(minutes=run.minutes) < now - timedelta(minutes=5):
                    appliance.runs = merge_runs([*appliance.runs, run], appliance.kind)[-RUNS_KEPT:]
                    self._consume(appliance.id, run.start)
                    changed = True
        before = len(self.planned)
        self.planned = [p for p in self.planned if p.window_end > now]
        signalled = self._signal_starts(now)
        starting_now = {a for a in self.appliances if self.starting(a, now) is not None}
        if starting_now != self._starting:
            self._starting = starting_now
            changed = True
        if changed or signalled or len(self.planned) != before:
            self._save()
            self._changed(replan=changed or len(self.planned) != before)

    def _signal_starts(self, now: datetime) -> bool:
        """B36 automatic start: at the start of a planned run, say "start now" once (event and
        ``binary_sensor.zephyr_<appliance>_start``). The start is fixed from then on, so the plan
        does not move it any more; switching the appliance on is left to an automation."""
        due = due_starts(self.planned, now)
        for run in due:
            appliance = self.appliances.get(run.appliance)
            if appliance is None or run.start is None:
                continue
            run.signalled_at = now
            run.fixed_start = run.start
            minutes = int(run.details.get("minutes") or len(appliance.profile()))
            self.hass.bus.async_fire(
                EVENT_APPLIANCE_START,
                {
                    "appliance": appliance.name,
                    "appliance_id": appliance.id,
                    "kind": appliance.kind,
                    "start": run.start.isoformat(),
                    "finish": (run.start + timedelta(minutes=minutes)).isoformat(),
                    "done_before": run.window_end.isoformat(),
                },
            )
            LOGGER.info("Start %s now (planned start %s)", appliance.name, dt_util.as_local(run.start).strftime("%H:%M"))
        return bool(due)

    def starting(self, appliance_id: str, now: datetime | None = None) -> PlannedRun | None:
        return starting(self.planned, appliance_id, now or dt_util.utcnow())

    def _consume(self, appliance_id: str, started: datetime) -> None:
        """A run seen on the plug fulfils the first planned run of that appliance whose window it started in."""
        for index, planned in enumerate(self.planned):
            if planned.appliance == appliance_id and planned.window_start - timedelta(minutes=30) <= started <= planned.window_end:
                del self.planned[index]
                return

    # --- planning ----------------------------------------------------------------------

    def plan(
        self,
        appliance_id: str,
        runs: int = 1,
        start_after: datetime | None = None,
        done_before: datetime | None = None,
        fixed_start: datetime | None = None,
    ) -> list[PlannedRun]:
        """Announce runs; the window is the appliance's standard one unless given."""
        appliance = self.appliances[appliance_id]
        now = dt_util.now()
        added = self.new_runs(appliance_id, runs, start_after, done_before, fixed_start)
        self.planned.extend(added)
        if appliance.kind == WASHER:
            added += self._dryers_along(appliance_id, now)
        self._save()
        self._changed()
        return added

    def new_runs(
        self,
        appliance_id: str,
        runs: int = 1,
        start_after: datetime | None = None,
        done_before: datetime | None = None,
        fixed_start: datetime | None = None,
    ) -> list[PlannedRun]:
        """The runs ``plan`` would announce, not stored (also for a preview)."""
        appliance = self.appliances[appliance_id]
        start, end = appliance.window(dt_util.now())
        start = start_after or start
        end = done_before or end
        if fixed_start is not None:
            end = max(end, fixed_start + timedelta(minutes=len(appliance.profile())))
        after = None
        if appliance.kind in DRYERS:
            washers = [a.id for a in self.appliances.values() if a.kind == WASHER]
            after = next((w for w in washers if any(p.appliance == w for p in self.planned)), None)
        parts = tuple(appliance.parts) if start_after is None and done_before is None else ()
        return [PlannedRun(appliance_id, start, end, fixed_start, after, parts=parts) for _ in range(max(runs, 1))]

    def run_view(self, run: PlannedRun) -> dict[str, Any]:
        """A planned run for the contract (OPDRACHT-zephyr-api-appliance-plan §1): its chosen
        start, finish and costs; ``None`` while the planner has not placed it yet."""
        appliance = self.appliances.get(run.appliance)
        start = run.start
        minutes = run.details.get("minutes")
        # The fields of contract v1 stay as they were (``appliance`` is the id there); new ones added.
        view: dict[str, Any] = run.as_dict() | {
            "appliance_id": run.appliance,
            "name": appliance.name if appliance is not None else run.appliance,
            "best_start": None if start is None else start.isoformat(),
            "finish": None if start is None or not minutes else (start + timedelta(minutes=int(minutes))).isoformat(),
        }
        for key in ("cost", "cost_now", "saving", "kwh", "minutes", "solar_share"):
            view[key] = run.details.get(key) if start is not None else None
        if run in self.planned:
            view["index"] = self.planned.index(run)
        return view

    def contract_list(self) -> list[dict[str, Any]]:
        """For ``zephyr.get_appliances``: id, name, kind and the profile the planner uses."""
        out = []
        for a in self.appliances.values():
            profile = a.profile()
            out.append(
                {
                    "appliance_id": a.id,
                    "name": a.name,
                    "kind": a.kind,
                    "plug": a.power_entity is not None,
                    "profile": {"kwh": round(sum(profile) / 60000, 3), "minutes": len(profile), "source": a.profile_source},
                }
            )
        return out

    def plan_response(self) -> dict[str, Any]:
        """For ``zephyr.get_plan`` → ``appliances``."""
        return {"planned": [self.run_view(p) for p in self.planned]}

    def _fire_plan_changed(self) -> None:
        """Event ``zephyr_appliance_plan_changed`` per appliance whose runs moved, changed in cost
        or went away; not for a calculation that left them as they were, nor for a run that the
        planner has not placed yet."""
        for appliance in self.appliances.values():
            runs = self.runs_of(appliance.id)
            if any(r.start is None for r in runs):
                continue
            key = tuple((r.window_start, r.start, round(float(r.details.get("cost") or 0.0), 2)) for r in runs)
            if appliance.id not in self._fired and not key:
                self._fired[appliance.id] = key
                continue
            if self._fired.get(appliance.id) == key:
                continue
            self._fired[appliance.id] = key
            self.hass.bus.async_fire(
                EVENT_APPLIANCE_PLAN_CHANGED,
                {"appliance": appliance.name, "appliance_id": appliance.id, "planned": [self.run_view(r) for r in runs]},
            )

    def _dryers_along(self, washer_id: str, now: datetime) -> list[PlannedRun]:
        """Dryers set to run after the washing: one run each, after the last wash (none if one is planned)."""
        added: list[PlannedRun] = []
        for dryer in self.appliances.values():
            if dryer.kind not in DRYERS or not dryer.after_washer or any(p.appliance == dryer.id for p in self.planned):
                continue
            start, end = dryer.window(now)
            run = PlannedRun(dryer.id, start, end, None, washer_id, parts=tuple(dryer.parts))
            self.planned.append(run)
            added.append(run)
        return added

    def clear(self, appliance_id: str | None = None) -> int:
        before = len(self.planned)
        along = {
            a.id
            for a in self.appliances.values()
            if appliance_id is not None
            and self.appliances.get(appliance_id) is not None
            and self.appliances[appliance_id].kind == WASHER
            and a.after_washer
        }
        # Clearing the washing also clears the dryer runs that were planned along with it.
        self.planned = [
            p
            for p in self.planned
            if appliance_id is not None and p.appliance != appliance_id and not (p.appliance in along and p.after == appliance_id)
        ]
        self._save()
        self._changed()
        return before - len(self.planned)

    def remove(self, index: int) -> bool:
        """Remove one planned run (its place in ``planned``)."""
        if not 0 <= index < len(self.planned):
            return False
        del self.planned[index]
        self._save()
        self._changed()
        return True

    def profiles(self) -> dict[str, list[float]]:
        return {a.id: a.profile() for a in self.appliances.values()}

    def planning_profiles(self) -> dict[str, list[float]]:
        """The profiles as the planner adds them to the expected use.

        With a plug, the plug's use is left out of the house profile (0.8.54), so a planned run
        counts in full. Without a plug its usual runs are already in the house profile: a planned
        run then counts for ``NO_PLUG_SHARE`` (SPEC-geplande-verbruikers §3.2), so a dishwasher
        on a schedule is not counted twice.
        """
        return {a.id: a.profile() if a.power_entity else [w * NO_PLUG_SHARE for w in a.profile()] for a in self.appliances.values()}

    def runs_of(self, appliance_id: str) -> list[PlannedRun]:
        return [p for p in self.planned if p.appliance == appliance_id]

    def published(self) -> None:
        """The planner placed the runs (best starts set): update the entities."""
        self.full_use(self.planned)
        self._changed(replan=False)

    def full_use(self, runs: list[PlannedRun]) -> None:
        for run in runs:
            appliance = self.appliances.get(run.appliance)
            if appliance is not None and not appliance.power_entity and "kwh" in run.details:
                # Show the run's full use; the plan counted only part of it on top of the profile.
                run.details["counted_kwh"] = run.details["kwh"]
                run.details["kwh"] = round(run.details["kwh"] / NO_PLUG_SHARE, 3)

    def by_name(self, name: str) -> Appliance | None:
        lowered = name.strip().lower()
        return next((a for a in self.appliances.values() if a.name.lower() == lowered or a.id == name), None)

    def view(self) -> dict[str, Any]:
        """Appliances and planned runs for the panel (SPEC-ui-planner §4.1)."""
        appliances = []
        for a in self.appliances.values():
            profile = a.profile()
            item: dict[str, Any] = {
                "id": a.id,
                "name": a.name,
                "kind": a.kind,
                "plug": a.power_entity is not None,
                "running": a.running,
                # OPDRACHT-apparaat-uitgestelde-start §2: a run planned, a few watts: waiting for its delayed start.
                "waiting": a.waiting_at(dt_util.utcnow(), bool(self.runs_of(a.id))),
                "threshold_w": round(a.threshold, 1),
                "profile": a.profile_source,
                "runs_seen": a.counted_runs,
                "runs_ignored": len(a.runs) - a.counted_runs,
                # §4.2.4: always on and no run in 7 days: part of the base use, not to plan.
                "base_load": a.base_load(dt_util.utcnow()),
                "kwh": round(sum(profile) / 60000, 3),
                "minutes": len(profile),
                "window": {"from": a.window_from or None, "until": a.window_until},
                # The chosen parts of the day, or those the old window from–until covers.
                "parts": a.parts or parts_from_window(a.window_from, a.window_until),
                "after_washer": a.after_washer,
            }
            if a.profile_source == "learned":
                item["profile_w"] = [round(w) for w in profile]
            # OPDRACHT-apparaten-relais-naar-paneel §1: the last runs and the plug's base, as in the diagnostics.
            item["runs"] = [r.summary() for r in a.runs[-RUNS_KEPT:]]
            item["base_w"] = round(a.base_w, 1)
            appliances.append(item)
        planned = []
        for index, p in enumerate(self.planned):
            after = self.appliances.get(p.after) if p.after else None
            planned.append(
                {
                    "index": index,
                    "appliance": p.appliance,
                    "window_start": p.window_start.isoformat(),
                    "window_end": p.window_end.isoformat(),
                    "fixed_start": None if p.fixed_start is None else p.fixed_start.isoformat(),
                    "after": None if after is None else after.name,
                    "best_start": None if p.best_start is None else p.best_start.isoformat(),
                    **p.details,
                }
            )
        return {"revision": self.revision, "appliances": appliances, "planned": planned}

    def diagnostics(self) -> dict[str, Any]:
        return {
            "appliances": [
                {
                    "name": a.name,
                    "kind": a.kind,
                    "plug": a.power_entity is not None,
                    "profile": a.profile_source,
                    "kwh": round(sum(a.profile()) / 60000, 3),
                    "minutes": len(a.profile()),
                    "runs_seen": a.counted_runs,
                    "running": a.running,
                    "waiting": a.waiting_at(dt_util.utcnow(), bool(self.runs_of(a.id))),
                    "threshold_w": round(a.threshold, 1),
                    "base_w": round(a.base_w, 1),
                    "base_load": a.base_load(dt_util.utcnow()),
                    # §4.2.1: the last runs, counted or not and why.
                    "runs": [r.summary() for r in a.runs[-RUNS_KEPT:]],
                }
                for a in self.appliances.values()
            ],
            "planned": [
                {
                    **p.as_dict(),
                    "appliance": self.appliances[p.appliance].name if p.appliance in self.appliances else p.appliance,
                    "best_start": None if p.best_start is None else p.best_start.isoformat(),
                    **p.details,
                }
                for p in self.planned
            ],
        }


def _watts(value: str) -> float | None:
    if value in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _state_of(state: Any) -> str:
    """A state from ``minimal_response``: a State, or a dict with ``state``."""
    return str(state.get("state")) if isinstance(state, dict) else str(state.state)


def _changed_at(state: Any) -> datetime | None:
    if isinstance(state, dict):
        value = state.get("last_changed")
        if isinstance(value, str):
            return dt_util.parse_datetime(value)
        return value if isinstance(value, datetime) else None
    changed = getattr(state, "last_changed", None)
    return changed if isinstance(changed, datetime) else None
