"""Runs the engine in Home Assistant: P1 events in, decisions out.

Shadow mode (default): the engine computes what ZEPHYR would do with a virtual
set; nothing is sent. Live mode (``switch.zephyr_control``, M4b): the commands
go to the sets through one writer per set.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any, Final

from homeassistant.components import persistent_notification
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, RESTART_EXIT_CODE, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfEnergy, UnitOfPower
from homeassistant.core import Event, EventStateChangedData, EventStateReportedData, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_state_report_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ALL_SETS_ACTIVE,
    CONF_EQUAL_POWER,
    CONF_EXCLUDED_AIRCOS,
    CONF_EXCLUDED_CLIMATE,
    CONF_EXCLUDED_ENERGY,
    CONF_EXCLUDED_MODES,
    CONF_FUSE_MARGIN,
    CONF_GRID_PHASES,
    CONF_GROUP_FUSE,
    CONF_MAIN_FUSE,
    CONF_MAX_CHARGE_POWER,
    CONF_MAX_DELIVER_POWER,
    CONF_MAX_GRID_IMPORT,
    CONF_MAX_SOC,
    CONF_MIN_POWER_CHARGE,
    CONF_MIN_POWER_DELIVER,
    CONF_MIN_POWER_RESTART_MARGIN,
    CONF_MIN_SOC,
    CONF_P1_CURRENT,
    CONF_P1_ENTITY,
    CONF_P1_EXPORT,
    CONF_P1_IMPORT,
    CONF_P1_PHASE,
    CONF_P1_PHASE_EXPORT,
    CONF_P1_SOURCE,
    CONF_P1_VOLTAGE,
    CONF_PEAK_MONTH_ENTITY,
    CONF_PEAK_RESERVE,
    CONF_PEAK_SHAVING,
    CONF_PEAK_TARGET,
    CONF_PREFERRED_SET,
    CONF_PRICE_ENTITY,
    CONF_SOLAR_MIN_ON,
    CONF_SOLAR_POWER,
    CONF_SOLAR_SHED,
    CONF_SOLAR_START_POWER,
    CONF_SOLAR_START_WINDOW,
    CONF_SOLAR_STOP_DELAY,
    CONF_SWAP_KWH,
    CONF_TARGET_GRID_CHARGE,
    CONF_TARGET_GRID_DELIVER,
    CONF_TARIFF_GRID_AREA,
    CONF_TARIFF_REGION,
    DEFAULT_EXCLUDED_MODES,
    DEFAULT_MIN_POWER_RESTART_MARGIN,
    DOMAIN,
    GRID_PHASES_ONE,
    GRID_PHASES_THREE,
    LOGGER,
    P1_SOURCE_PAIR,
    SCAN_INTERVAL_ACTIVE,
    SCAN_INTERVAL_IDLE,
)
from .core.aircos import (
    AircoConfig,
    MeterGroup,
    PowerShare,
    aircos_from_options,
    configured_power_pairs,
    meter_groups,
    meter_kind,
    meter_value,
    not_from_battery,
)
from .core.calibration import SetCalibration
from .core.device_table import min_power_floor, min_power_of
from .core.engine import Mode, SetView, StepResult, ZephyrEngine, fuse_groups, within_groups
from .core.excluded_load import ExcludedLoad, ExcludedLoads, exclusion_for_controller
from .core.grid_guard import NOMINAL_V, PhaseReading, headroom
from .core.grid_history import GridHistory
from .core.phase_suggest import PhaseSuggest
from .core.plan_execution import QuarterActions
from .core.self_use import (
    DEFAULT_MINUTES,
    MAX_MINUTES,
    MIN_MINUTES,
    OFFLINE_STOP_S,
    PHASES,
    SOLAR_STOP_W,
    Measurement,
    phase_watts,
    snapshot,
)
from .core.settings import Settings
from .core.shortfall import ShortfallWatch, sample_from
from .core.small_power import ForeignChange
from .core.solar_now import CounterPower, total, watts
from .core.stroom import ZERO_REASONS, RegulationLog, ZeroScore
from .core.test_summary import IdleSmall, summarize
from .core.zensdk import GRID_OFF_OFF, GRID_OFF_ON, offgrid_command, power_command, standby_command
from .handover import Handover, park, take
from .log_file import FLUSH_EVERY, MAX_LINES, LogFile
from .solar_counters import solar_counter_entities, solar_counter_total
from .writer import HOUR, SetWriter

if TYPE_CHECKING:
    from . import ZephyrConfigEntry, ZephyrRuntime

LIVE_HISTORY = 20
WATCH_REPORTS_FOR = 30.0
"""s after a command during which every new report of the sets is logged too."""


def _number(state: State | None) -> float | None:
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


def _p1_watts(state: State | None) -> float | None:
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, ""):
        return None
    try:
        value = float(state.state)
    except ValueError:
        return None
    if state.attributes.get("unit_of_measurement") == UnitOfPower.KILO_WATT:
        value *= 1000
    return value


LEFTOVER_AFTER_S = 60.0
"""s after the restart before a command that keeps running is stopped (SPEC-planner §7)."""
LEFTOVER_WATCH_S = 600.0
"""s after the restart that ZEPHYR watches for such a command."""

_sleep = asyncio.sleep
"""The own-use measurement waits through this (a test replaces it to move the clock)."""


INHERITED_PLAN_FOR: Final = timedelta(minutes=15)
"""How long the plan of before a reload may be used while the new planner calculates (scan #11)."""


FAILED_START_W: Final = 50
"""A set blocked after a failed start that does (almost) nothing is not a second controller; one that runs is."""
LAST_LIMITS_KEY: Final = "_last_limits"
P1_QUALITY_KEY: Final = "_p1_quality"
SHORTFALL_KEY: Final = "_shortfall"
CALIBRATION_KEY: Final = "_set_calibration"
TWIN_DRIFT_LOG: Final = 0.5
START_FAILURES_ISSUE: Final = 3
"""More failed starts than this in an hour: a repair issue."""
ISSUE_START_FAILURES: Final = "start_failures"
"""%-points per hour (over at least 3 h) before a drifting twin is logged."""  # the shortfall periods per set, over a restart
"""Key in the writes store with the P1 stale and invalid events of the last 24 h."""
"""Key in the writes store with the last own limits per set (scan #17)."""


AGE_LOGGED_S = 3.0
"""A report age in the log only from this many seconds (diagnostics option B, 7-12)."""


def compact_params(params: dict[str, Any] | None, setpoint: int | None, p1: int | None) -> dict[str, Any]:
    """The reason's parameters without ``power`` = |setpoint| and ``grid`` = p1: the line says
    that already (``core.events.full_params`` puts them back)."""
    out = dict(params or {})
    if setpoint and out.get("power") == abs(setpoint):
        out.pop("power")
    if p1 is not None and out.get("grid") == p1 and setpoint is not None and setpoint < 0:
        out.pop("grid")
    return out


class ZephyrControl:
    """Owns the engine and feeds it."""

    def __init__(self, hass: HomeAssistant, entry: ZephyrConfigEntry, runtime: ZephyrRuntime) -> None:
        self.peak_days: dict[str, dict[str, float]] = {}
        """Short peaks the step filter left to the grid, per local day (kWh, holds)."""
        self._peak_day: str | None = None
        self._peak_base: tuple[float, int] | None = None
        self.hass = hass
        self.entry = entry
        self.runtime = runtime
        options = entry.options
        self.p1_pair: tuple[str, str] | None = None
        if options.get(CONF_P1_SOURCE) == P1_SOURCE_PAIR and options.get(CONF_P1_IMPORT) and options.get(CONF_P1_EXPORT):
            self.p1_pair = (options[CONF_P1_IMPORT], options[CONF_P1_EXPORT])
        self.p1_entity: str | None = None if self.p1_pair else options.get(CONF_P1_ENTITY)
        self._pair_pending: Callable[[], None] | None = None
        self.phase_entities: list[tuple[str | None, str | None]] = [
            (options.get(imp) or None, (options.get(exp) or None) if self.p1_pair else None)
            for imp, exp in zip(CONF_P1_PHASE, CONF_P1_PHASE_EXPORT, strict=True)
        ]
        if options.get(CONF_GRID_PHASES, GRID_PHASES_ONE) != GRID_PHASES_THREE:
            # One phase: the per-phase sensors are kept in the options but not used.
            self.phase_entities = [(None, None)] * len(CONF_P1_PHASE)
        """Per phase (power or import, export): optional, for the grid history (diagnostics) and the grid guard."""
        self.three_phases = options.get(CONF_GRID_PHASES, GRID_PHASES_ONE) == GRID_PHASES_THREE
        count = 3 if self.three_phases else 1
        self.current_entities: list[str | None] = [options.get(k) or None for k in CONF_P1_CURRENT[:count]]
        self.voltage_entities: list[str | None] = [options.get(k) or None for k in CONF_P1_VOLTAGE[:count]]
        """Current and voltage per phase for the grid guard (OPDRACHT-max-vermogen-en-netgrens B)."""
        self.grid_history = GridHistory(lambda: dt_util.utcnow().isoformat(timespec="seconds"))
        self.phase_suggest = PhaseSuggest()
        """OPDRACHT-sets-naam-fase §5: which phase each set is on, from its jumps (a suggestion)."""
        self.engine = ZephyrEngine(settings_from_options(entry.options), Mode.ZERO_METER)
        self._twin_cost_at: tuple[Any, tuple[float, float, float, float]] | None = None
        self.min_power_source: dict[str, str] = {}
        """MEET-W9 §7.1.7: where each smallest power comes from: ``user``, ``model`` or ``default``."""
        self.engine.update_settings(self.engine.settings.with_changes(**self._min_power(entry.options)))
        self.user_max_soc = self.engine.settings.max_soc
        self.calibration_active = False
        self.calibration_rest = False
        """Calibration (SPEC-planner §3.5): upper limit 100 %; at 100 % no delivering until the set calibrated."""
        self.set_calibration_watch = SetCalibration()
        """A set calibrating by itself (``socStatus`` 1): that set does not deliver (at most 2 h)."""
        self.engine.enable_twin()  # shadow mode: a virtual set carries out the commands (core/twin.py)
        self.shadow = True
        self.wanted_live = False
        """The user wants live control; the switch keeps this over restarts. A start that cannot
        go live yet (P1 or set not there) keeps it, so ZEPHYR goes on trying."""
        self.live_history: deque[dict[str, Any]] = deque(maxlen=LIVE_HISTORY)
        """Switches between live and shadow with the reason, kept over restarts (diagnostics)."""
        self._live_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.live")
        self._foreign_seen: list[dict[str, Any]] = []
        self.result: StepResult | None = None
        self.log: deque[dict[str, Any]] = deque(maxlen=MAX_LINES)
        self.log_file = LogFile(hass, entry.entry_id, self.log)
        """The log over the last 48 hours, kept over restarts (log_file.py)."""
        self._listeners: list[Callable[[], None]] = []
        self._previous_mode = Mode.ZERO_METER
        self.writers = {key: SetWriter(hass, c) for key, c in runtime.coordinators.items()}
        for key, writer in self.writers.items():
            writer.on_written = partial(self._count_written, key)
            writer.on_superseded = partial(self._count_superseded, key)
        self.engine.day_of = lambda _now: dt_util.now().date().isoformat()
        self.engine.wall_of = lambda _now: time.time()
        self._peak_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.peak")
        self.peak_month_entity: str | None = None
        self.peak_possible = False
        self.configure_peak(entry.options)
        self.engine.clock = lambda: dt_util.utcnow().isoformat(timespec="seconds")
        self._writes_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.writes")
        self._last_own: dict[str, dict[str, int]] = {}
        self._logged_probe_seq = 0
        self.offgrid: dict[str, dict[str, Any]] = {}
        """OPDRACHT-offgrid-stopcontact: per set the user's last socket command (wanted, pending,
        tries, failed_at, the mode reported when it failed, writes, last write)."""
        self.shortfalls: dict[str, ShortfallWatch] = {}
        self._message_ids: dict[str, tuple[int, int | None]] = {}
        self._writes_restored = False
        """The writes store was read (or the engine was handed over): before that nothing is saved."""
        self._set_restart: dict[str, tuple[float, str, dict[str, Any]]] = {}
        """Per set: when it last restarted or came back, why (``offline``, ``ts_back``,
        ``message_id_back``) and the values before and after (OPDRACHT-restart-rewrite-en-historie §2.1)."""
        self._report_seen: dict[str, tuple[float, int | None]] = {}
        """Per set: monotonic time and ``timestamp`` of the last new report."""
        self._restart_rewritten: dict[str, float] = {}
        self._restart_rewrites: dict[str, deque[float]] = {}
        """Per set: monotonic times of ``restart_rewrite``, for ``restart_rewrite_24h``."""
        """§2.4: per set the restart for which ZEPHYR already wrote its own limits again."""
        """OPDRACHT-set-vermogen-temperatuur: per set the periods it did less than its limit."""
        self._stuck_notified: set[str] = set()
        """Sets with a notification for a stuck shortfall (§2.2)."""
        self._shortfall_seen: dict[str, Any] = {}
        """Per set the last limits ZEPHYR wrote before the restart (scan #17)."""
        self.live_since: float | None = None
        self.price_entity: str | None = options.get(CONF_PRICE_ENTITY)
        self._foreign: deque[float] = deque(maxlen=20)
        self._checked_report: dict[str, int | None] = {}
        self._reverted: dict[str, bool] = {}
        self._shadow_limits: dict[str, tuple[int | None, int, int]] = {}
        """Per set in shadow mode: report timestamp and limits (in, out) last seen."""
        self.foreign_in_shadow: dict[str, float] = {}
        self.foreign_changes: deque[ForeignChange] = deque(maxlen=50)
        """Every limit change by another system (OPDRACHT-klein-vermogen-vreemde-sturing)."""
        """Per set: when (monotonic) its limits last changed in shadow mode without a write of ZEPHYR."""
        self._smartmode_issues: dict[str, int] = {}
        """Per set: does the last checked report show the fall-back to smartMode 0 (one count per fall-back)."""
        self.test: dict[str, Any] | None = None
        self.tests: deque[dict[str, Any]] = deque(maxlen=10)
        """Summaries of the last write tests (MEET-W9 §6): one diagnostics download after a series."""
        self._test_started = 0.0
        self._test_seen: dict[str, int | None] = {}
        self.idle_small = IdleSmall()
        """How long and with how much import the engine stood still below ``min_power`` (MEET-W9 §7.1.7)."""
        self.p1_watts: float | None = None
        """Last P1 value (W, + import) and when it came (monotonic); read by the cost log."""
        self.p1_at: float | None = None
        self._p1_gap_since: float | None = None
        self.p1_gaps: deque[tuple[float, float]] = deque(maxlen=500)
        """Hiccups of the P1 entity: (monotonic end, length in s); kept over a reload."""
        self._test_task: asyncio.Task[None] | None = None
        # B41: loads the battery may not feed (the air conditioners while heating; OPDRACHT-meerdere-aircos).
        self.consumers: list[AircoConfig] = aircos_from_options(
            options, energy_key=CONF_EXCLUDED_ENERGY, climate_key=CONF_EXCLUDED_CLIMATE, list_key=CONF_EXCLUDED_AIRCOS
        )
        """All large consumers in the list (OPDRACHT-verbruikers-temperatuur)."""
        self.aircos: list[AircoConfig] = not_from_battery(self.consumers)
        """Those the battery may not feed (B41); a heat pump that may run from the battery is not here."""
        modes = options.get(CONF_EXCLUDED_MODES, DEFAULT_EXCLUDED_MODES)
        # OPDRACHT-airco-gedeelde-meter: air conditioners with the same counter (a multi-split) share
        # one load; the meter, the stored factor and the sums count it once.
        self.airco_groups: list[MeterGroup] = meter_groups(self.aircos)
        # OPDRACHT-airco-standen: each member with its own modes (the shared list only for none).
        group_loads = {
            g.key: ExcludedLoad(
                modes,
                has_climate=g.all_have_climate,
                modes_by_source={a.id: a.excluded_modes for a in g.members if a.climate_entity},
            )
            for g in self.airco_groups
        }
        self.excluded: ExcludedLoads | None = (
            ExcludedLoads((a.id, group_loads[g.key]) for g in self.airco_groups for a in g.members) if self.aircos else None
        )
        # OPDRACHT-airco-buitenunit-stroom: meters of several counters that report one outdoor unit.
        self.power_share = PowerShare()
        # Over all large consumers with a meter: also those without a blocked mode (ordinary use).
        self.consumer_groups: list[MeterGroup] = meter_groups(self.consumers)
        self.power_share.fixed = configured_power_pairs(self.consumer_groups, self._devices_of(self.consumer_groups))
        self._power_groups: list[tuple[list[str], str]] = []
        self._apply_power_groups()
        self.excluded_energy: str | None = self.aircos[0].energy_entity if self.aircos else None
        self.excluded_climate: str | None = self.aircos[0].climate_entity if self.aircos else None
        self.airco_meter_units: dict[str, str | None] = {}
        """Per air conditioner the unit of a meter ZEPHYR does not know (W, kW, A, mA only)."""
        self._airco_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.aircos")
        # Measurement of the sets' own use (standby against awake at 0 W; SPEC-meerdere-sets V16).
        self.self_use: Measurement | None = None
        self.self_use_last: dict[str, Any] | None = None
        self._self_use_task: asyncio.Task[None] | None = None
        self._self_use_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.self_use")
        self._twin_checked = -1e9
        self._starts_checked = -1e9
        self._starts_issue = False
        self._twin_drift_logged: dict[Any, float] = {}
        from .small_power import SmallPower

        self.small_power = SmallPower(hass, self, entry.entry_id)
        """OPDRACHT-meting-klein-vermogen: the measurement with one button, and the passive count."""
        self._leftover: dict[str, Any] | None = None
        self.leftover_stopped: list[dict[str, Any]] = []
        """Commands that kept running after a restart in shadow mode and were stopped (diagnostics)."""
        # Solar the sets do not see (panel *Nu*): inverter power sensors, else an estimate from the counter.
        self.solar_power_entities: list[str] = list(options.get(CONF_SOLAR_POWER) or [])
        self.solar_shed_entities: set[str] = set(options.get(CONF_SOLAR_SHED) or [])
        self.solar_energy: list[str] = solar_counter_entities(options)
        self.solar_counter = CounterPower()
        self.zero = ZeroScore()
        self.regulation = RegulationLog()
        """The last 10 minutes of the controller (screen Stroom)."""
        """How well the meter stayed at its target today (screen Stroom)."""
        self._zero_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.zero")
        self._watch_reports_until = 0.0
        self._last_logged_ac: list[int] | None = None
        self._last_logged_mode: str | None = None
        self.plan_execution = QuarterActions()
        """Seconds per plan action and reason per quarter, for the cost log (scan #10)."""
        self.handed_over = False
        self.inherited_plan: Any = None
        """The plan of the setup before a reload, until the planner has a new one (scan #11)."""
        self.inherited_until: datetime | None = None
        self.reload_reason: list[str] | None = None
        """The options that asked for a reload (names only), for the log at the hand-over."""
        """This setup took the control over from the previous one (reload, handover.py)."""
        self._adopt(take(hass, entry.entry_id))

    # --- lifecycle ----------------------------------------------------------

    def _adopt(self, handover: Handover | None) -> None:
        """Go on with the engine of the previous setup after a reload: same setpoint, P1, set
        states (``acMode``) and live state, so no 0 W, no relay switch and no wait for the P1."""
        if handover is None:
            return
        if set(handover.writers) != set(self.writers):
            # Other sets than before: start fresh, and the old sets to 0 W if they were live.
            if handover.live:
                self.hass.async_create_background_task(handover.zero(), "zephyr: sets changed at reload, sets to 0 W")
            return
        engine = handover.engine
        engine.abort_probe()  # §2.5: no probe runs on into the new setup
        self._logged_probe_seq = engine.probe_seq  # those are in the log already
        engine.update_settings(self.engine.settings)
        self.engine = engine
        self.user_max_soc = engine.settings.max_soc
        self._previous_mode = engine.mode
        self.p1_watts, self.p1_at = handover.p1_watts, handover.p1_at
        self.p1_gaps.extend(handover.p1_gaps)
        for key, writer in self.writers.items():
            old = handover.writers[key]
            writer.last_props, writer.last_at, writer.limits_before = old.last_props, old.last_at, old.limits_before
            writer.last_limits, writer.limits_at = old.last_limits, old.limits_at
            writer.last_ac_mode, writer.ac_mode_at = old.last_ac_mode, old.ac_mode_at
            writer.recent.extend(old.recent)
        self.live_history.extend(handover.live_history)
        self.shortfalls.update(handover.shortfalls)
        if handover.set_calibration is not None:
            self.set_calibration_watch = handover.set_calibration
        if handover.plan is not None:
            self.inherited_plan = handover.plan
            self.inherited_until = dt_util.utcnow() + INHERITED_PLAN_FOR
        self.handed_over = True
        if handover.live:
            self.shadow = False
            self.wanted_live = True
            self.live_since = handover.live_since
        LOGGER.info("ZEPHYR took over the running control after the reload (%s)", "live" if handover.live else "shadow mode")

    def _hand_over(self) -> None:
        """Unload for a reload: park the control for the next setup instead of 0 W (handover.py)."""
        live = not self.shadow
        changed = self.reload_reason or ["unknown"]
        if live:
            self.note_live("handover", "reload", changed=changed)
        self._log_event("handover", live=live, changed=changed)
        park(
            self.hass,
            self.entry.entry_id,
            Handover(
                engine=self.engine,
                live=live,
                live_since=self.live_since,
                p1_watts=self.p1_watts,
                p1_at=self.p1_at,
                p1_gaps=list(self.p1_gaps),
                writers=self.writers,
                live_history=list(self.live_history),
                zero=self._all_to_zero,
                plan=self.runtime.planner.outcome if self.runtime.planner is not None else None,
                shortfalls=dict(self.shortfalls),
                set_calibration=self.set_calibration_watch,
            ),
        )
        self.shadow = True  # this setup writes nothing more

    @callback
    def _track_peaks(self) -> None:
        """Short peaks left to the grid per local day (PLANNING 1.3), 14 days in memory."""
        today = dt_util.now().date().isoformat()
        kwh, holds = self.engine.peak_kwh, self.engine.grid_filter.holds
        if self._peak_day != today or self._peak_base is None:
            self._peak_day, self._peak_base = today, (kwh, holds)
        base_kwh, base_holds = self._peak_base
        self.peak_days[today] = {"kwh": round(kwh - base_kwh, 4), "holds": holds - base_holds}
        for day in sorted(self.peak_days)[:-14]:
            del self.peak_days[day]

    def apply_options(self, options: Mapping[str, Any]) -> None:
        """Battery limits and zero-meter settings changed without a reload (UI-7)."""
        self.user_max_soc = float(_limits(options).get("max_soc", self.engine.settings.max_soc))
        limits = _limits(options)
        if self.calibration_active:
            limits["max_soc"] = 100.0
        # The distributor's options too: they used to wait for a restart of ZEPHYR.
        changes = {**limits, **_distributor_options(options), **self._min_power(options)}
        self.engine.update_settings(self.engine.settings.with_changes(**changes))
        self.solar_power_entities = list(options.get(CONF_SOLAR_POWER) or [])
        self.solar_shed_entities = set(options.get(CONF_SOLAR_SHED) or [])
        self.configure_peak(options)

    def configure_peak(self, options: Mapping[str, Any]) -> None:
        """OPDRACHT-capaciteitstarief: quarter peak shaving, only with Belgium (Flanders) in the tariffs."""
        tariffs = self.runtime.tariffs
        active = peak_shaving_active(self.hass, options, tariffs.table if tariffs is not None else None)
        self.peak_possible = peak_shaving_possible(self.hass, options, tariffs.table if tariffs is not None else None)
        self.engine.peak.configure(active, _kw(options.get(CONF_PEAK_TARGET)))
        self.peak_month_entity = (options.get(CONF_PEAK_MONTH_ENTITY) or None) if active else None

    def peak_tariff(self) -> dict[str, Any]:
        """The capacity tariff of the chosen grid area (€/kW/year excl. VAT), else the Flemish
        average; with ``eur_per_kw_month`` incl. VAT (OPDRACHT-capaciteitstarief §4, P5b: 6 %)."""
        options = self.runtime.options
        tariffs = self.runtime.tariffs
        area = options.get(CONF_TARIFF_GRID_AREA)
        found = None
        if tariffs is not None and tariffs.table is not None and area:
            found = tariffs.table.capacity_tariff(str(area), dt_util.now().date())
        rate = float(found["eur_per_kw_year"]) if found else PEAK_TARIFF_DEFAULT
        incl = bool(found.get("incl_vat")) if found else False
        per_year = rate if incl else rate * (1 + PEAK_VAT)
        return {
            "eur_per_kw_year": round(rate, 4),
            "incl_vat": incl,
            "source": "grid_area" if found else "default",
            "area": found.get("area") if found else None,
            "eur_per_kw_month": round(per_year / 12, 4),
        }

    def peak_reserve_kwh(self, usable_kwh: float, sets: int) -> tuple[float, str]:
        """kWh the planner keeps for peaks: the setting, else 2 kWh per set (the backtest), at most
        30 % of the usable energy; 0 when peak shaving is off."""
        if not self.engine.peak.enabled:
            return 0.0, "off"
        value = _kw(self.runtime.options.get(CONF_PEAK_RESERVE))
        if self.runtime.options.get(CONF_PEAK_RESERVE) is not None and value is None:
            return 0.0, "user"  # 0 filled in on purpose
        if value is not None:
            return min(value, usable_kwh), "user"
        return self.peak_reserve_auto(usable_kwh, sets), "auto"

    @staticmethod
    def peak_reserve_auto(usable_kwh: float, sets: int) -> float:
        """The automatic reserve for peaks: 2 kWh per set, at most 30 % of the usable charge."""
        return min(PEAK_RESERVE_PER_SET * max(sets, 1), usable_kwh * 0.3)

    def _read_meter_peak(self) -> None:
        """The meter's month peak (kW or W), when a sensor is chosen."""
        if self.peak_month_entity is None:
            return
        state = self.hass.states.get(self.peak_month_entity)
        try:
            value = float(state.state) if state is not None else None
        except (TypeError, ValueError):
            value = None
        if value is not None and state is not None and str(state.attributes.get("unit_of_measurement", "")).lower() == "w":
            value /= 1000
        self.engine.peak.meter_month_peak_kw = value if value is not None and 0 <= value < 100 else None

    async def _restore_peak(self) -> None:
        data = await self._peak_store.async_load()
        if isinstance(data, dict) and self.engine.peak.month is None:
            self.engine.peak.restore(data)

    async def _save_peak(self, _now: datetime | None = None) -> None:
        if self.engine.peak.month is not None:
            await self._peak_store.async_save(self.engine.peak.dump())

    def refresh_min_power(self) -> None:
        """Apply the model's standard again (a set reported its model after the start)."""
        self.engine.update_settings(self.engine.settings.with_changes(**self._min_power(self.runtime.options)))

    def min_power_model(self) -> tuple[int, int, str, tuple[int, int]]:
        """(deliver, charge, source, floor) of the model of set 1 (the set that starts first at low
        demand; MEET-W9 §7.1.4). Several models: the highest standard and floor of them."""
        products = [c.product for c in sorted(self.runtime.coordinators.values(), key=lambda c: c.number)] or [""]
        values = [min_power_of(p) for p in products]
        floors = [min_power_floor(p) for p in products]
        deliver = max(v[0] for v in values)
        charge = max(v[1] for v in values)
        source = "model" if all(v[2] == "model" for v in values) else "default"
        return deliver, charge, source, (max(f[0] for f in floors), max(f[1] for f in floors))

    def _min_power(self, options: Mapping[str, Any]) -> dict[str, Any]:
        """MEET-W9 §7.1: the user's value, else the model's standard; never below the model's floor."""
        deliver, charge, source, floor = self.min_power_model()
        out: dict[str, Any] = {}
        self.min_power_source = {}
        for key, conf, auto, low in (
            ("min_power", CONF_MIN_POWER_DELIVER, deliver, floor[0]),
            ("min_power_charge", CONF_MIN_POWER_CHARGE, charge, floor[1]),
        ):
            value = _total(options.get(conf))
            if value is not None:
                out[key], self.min_power_source[conf] = max(value, low), "user"
            else:
                out[key], self.min_power_source[conf] = auto, source
        margin = options.get(CONF_MIN_POWER_RESTART_MARGIN)
        out["min_power_restart_margin"] = int(float(margin)) if margin is not None else DEFAULT_MIN_POWER_RESTART_MARGIN
        return out

    def min_power_view(self) -> dict[str, Any]:
        """Diagnostics (MEET-W9 §7.1.7): the values used and where they come from."""
        s = self.engine.settings
        deliver, charge, source, floor = self.min_power_model()
        return {
            "deliver_w": s.min_power,
            "charge_w": s.min_for(1),
            "restart_margin_w": s.min_power_restart_margin,
            "source": dict(self.min_power_source),
            "model": {"deliver_w": deliver, "charge_w": charge, "source": source, "floor_w": list(floor)},
        }

    def set_calibration(self, active: bool, rest: bool) -> None:
        """Raise the set's upper SOC limit to 100 % while a calibration is due (one flash write
        each way, cause "calibration"), and hold delivering while the set calibrates at 100 %."""
        self.calibration_rest = rest
        if active == self.calibration_active:
            return
        self.calibration_active = active
        self.engine.limits_cause = "calibration"
        max_soc = 100.0 if active else self.user_max_soc
        self.engine.update_settings(self.engine.settings.with_changes(max_soc=max_soc))
        self._log_event("calibration_on" if active else "calibration_off", max_soc=max_soc)

    def async_start(self) -> Callable[[], None]:
        unsubs: list[Callable[[], None]] = []
        issue_id = "p1_missing"
        if self.p1_pair:
            unsubs.append(async_track_state_change_event(self.hass, list(self.p1_pair), self._on_pair_event))
            unsubs.append(async_track_state_report_event(self.hass, list(self.p1_pair), self._on_pair_event))
            watts = self._pair_watts()
            if watts is not None and not self.handed_over:  # handed over: the engine has the P1
                self._p1_value(watts)
            unsubs.append(self._cancel_pair_pending)
        elif self.p1_entity:
            unsubs.append(async_track_state_change_event(self.hass, [self.p1_entity], self._on_p1_changed))
            unsubs.append(async_track_state_report_event(self.hass, [self.p1_entity], self._on_p1_reported))
            watts = _p1_watts(self.hass.states.get(self.p1_entity))
            if watts is not None and not self.handed_over:  # handed over: the engine has the P1
                self._p1_value(watts)
        if self.excluded is not None:
            watched = self._airco_entities()
            unsubs.append(async_track_state_change_event(self.hass, list(watched), self._on_airco_event))
            for entity, roles in watched.items():
                for airco_id, role in roles:
                    self._airco_state(airco_id, role, self.hass.states.get(entity))
            unsubs.append(async_track_time_interval(self.hass, self._save_aircos, timedelta(minutes=5)))
            self.hass.async_create_task(self._restore_aircos(), "zephyr: restore the air conditioners")
        if self.solar_energy:
            unsubs.append(async_track_state_change_event(self.hass, self.solar_energy, self._on_solar_energy))
            self._solar_energy_total()
        if self.p1_pair or self.p1_entity:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        else:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="p1_missing",
            )
            unsubs.append(lambda: ir.async_delete_issue(self.hass, DOMAIN, issue_id))
        unsubs.append(async_track_time_interval(self.hass, self._on_tick, timedelta(seconds=1)))
        unsubs.append(async_track_time_interval(self.hass, self._save_zero, timedelta(minutes=5)))
        unsubs.append(async_track_time_interval(self.hass, self._save_peak, timedelta(minutes=5)))
        if not self.handed_over:
            self.hass.async_create_task(self._restore_peak(), "zephyr: restore the month peaks")
        unsubs.append(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._on_stop))
        self.hass.async_create_task(self._restore_zero(), "zephyr: restore the zero score")
        self.hass.async_create_task(self._restore_self_use(), "zephyr: restore the own-use measurement")

        async def small_power_setup() -> None:
            unsubs.extend(await self.small_power.async_setup())

        self.hass.async_create_task(small_power_setup(), "zephyr: restore the small-power measurement")
        if not self.handed_over:  # handed over: the engine still has its counters and history
            self.hass.async_create_task(self._restore_writes(), "zephyr: restore the write counters")
        else:
            self._writes_restored = True
        self.hass.async_create_task(self.log_file.async_restore(), "zephyr: restore the log")
        unsubs.append(async_track_time_interval(self.hass, self.log_file.async_flush, FLUSH_EVERY))
        if not self.handed_over:
            self.hass.async_create_task(self._restore_live_history(), "zephyr: restore the live history")
        unsubs.append(async_track_time_interval(self.hass, self._save_writes, timedelta(minutes=5)))

        def save_writes() -> None:
            self.hass.async_create_task(self._save_writes(), "zephyr: save the write counters")

        unsubs.append(save_writes)

        unsubs.append(self.log_file.flush_at_unload)
        self._apply_poll_interval()

        def stop() -> None:
            # First the hand-over or 0 W, so its log line is in the last flush (log_file.py).
            if self.entry.disabled_by is not None:
                if not self.shadow:
                    # Disabled while live: leave the sets at 0 W, not at the last power.
                    self.shadow = True
                    self.note_live("shadow", "disabled")
                    self.hass.async_create_background_task(self._all_to_zero(), "zephyr stop: sets to 0 W")
            else:
                # A reload (or a removal, async_remove_entry writes 0 W then): the next setup goes on.
                self._hand_over()
            for unsub in unsubs:
                unsub()
            if self._test_task is not None and not self._test_task.done():
                self._test_task.cancel()
            if self._self_use_task is not None and not self._self_use_task.done():
                self._self_use_task.cancel()
            task = self.small_power._task
            if task is not None and not task.done():
                self.small_power._stop_reason = "reload"
                task.cancel()

        return stop

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    # --- inputs -----------------------------------------------------------------

    @callback
    def _on_solar_energy(self, _event: Event[EventStateChangedData]) -> None:
        self._solar_energy_total()

    def _solar_energy_total(self) -> None:
        """The total of the solar counters; nothing while one of them is not readable."""
        kwh = solar_counter_total(self.hass, self.solar_energy)
        if kwh is not None:
            self.solar_counter.observe(kwh, time.monotonic())

    def external_solar(self) -> tuple[float | None, bool]:
        """Solar power (W) the sets do not see, and whether it is an estimate from the counter.

        ZEPHYR's own sensors are skipped: the sets' PV is already counted from the sets.
        """
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(self.hass)
        ids = [e for e in self.solar_power_entities if (entry := registry.async_get(e)) is None or entry.platform != DOMAIN]
        if ids:
            states = [self.hass.states.get(e) for e in ids]
            return total([None if s is None else watts(s.state, s.attributes.get("unit_of_measurement")) for s in states]), False
        if self.solar_energy:
            return self.solar_counter.power(time.monotonic()), True
        return None, False

    def external_solar_shed(self) -> float | None:
        """Of the external solar power (W), the part on the shed (inverters chosen as shed). None without one."""
        ids = [e for e in self.solar_power_entities if e in self.solar_shed_entities]
        if not ids:
            return None
        states = [self.hass.states.get(e) for e in ids]
        return total([None if s is None else watts(s.state, s.attributes.get("unit_of_measurement")) for s in states])

    def _devices_of(self, groups: list[MeterGroup]) -> dict[str, str | None]:
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(self.hass)
        out: dict[str, str | None] = {}
        for group in groups:
            if group.power_entity and (entry := registry.async_get(group.power_entity)) is not None:
                out[group.power_entity] = entry.device_id
        return out

    def _apply_power_groups(self) -> None:
        groups = self.power_share.groups()
        if groups == self._power_groups:
            return
        self._power_groups = groups
        if self.excluded is not None:
            members = {g.key: [a.id for a in g.members] for g in self.consumer_groups}
            self.excluded.set_power_groups([[a for key in keys for a in members.get(key, [key])] for keys, _how in groups])
        if groups:
            LOGGER.info("Air conditioners on one outdoor unit: %s", groups)

    def _sample_power_share(self, now: float) -> None:
        """OPDRACHT-airco-buitenunit-stroom: compare the meters (W or A) of all large consumers'
        counters, also those that may run from the battery."""
        groups = [g for g in self.consumer_groups if g.power_entity]
        if len(groups) < 2:
            return
        readings: dict[str, float | None] = {}
        for g in groups:
            state = self.hass.states.get(g.power_entity or "")
            unit = None if state is None else state.attributes.get("unit_of_measurement")
            readings[g.key] = (
                None if state is None or meter_kind(unit, state.attributes.get("device_class")) is None else meter_value(state.state, unit)
            )
        self.power_share.observe(now, readings)
        self._apply_power_groups()

    def power_shared_with(self) -> dict[str, dict[str, Any]]:
        """Per air conditioner the others on the same outdoor unit and how that was found."""
        members = {g.key: [a.id for a in g.members] for g in self.consumer_groups}
        out: dict[str, dict[str, Any]] = {}
        for keys, how in self._power_groups:
            ids = [a for key in keys for a in members.get(key, [key])]
            for airco_id in ids:
                out[airco_id] = {"with": [o for o in ids if o != airco_id], "how": how}
        return out

    def _airco_entities(self) -> dict[str, list[tuple[str, str]]]:
        """Entity → (meter group, role) for every entity of every meter group. The climate of each
        member is its own role ``climate:<id>``; counter and meters belong to the group once."""
        out: dict[str, list[tuple[str, str]]] = {}
        for group in self.airco_groups:
            for role, entity in (
                ("energy", group.energy_entity),
                ("meter", group.power_entity),
                ("voltage", group.voltage_entity),
                *((f"climate:{airco_id}", climate) for airco_id, climate in group.climates),
            ):
                if entity:
                    out.setdefault(entity, []).append((group.key, role))
        return out

    @callback
    def _on_airco_event(self, event: Event[EventStateChangedData]) -> None:
        for airco_id, role in self._airco_entities().get(event.data["entity_id"], []):
            self._airco_state(airco_id, role, event.data["new_state"])

    def _airco_state(self, airco_id: str, role: str, state: State | None) -> None:
        source = ""
        if role.startswith("climate:"):
            role, source = "climate", role.removeprefix("climate:")
        if self.excluded is None or airco_id not in self.excluded.loads:
            return
        load = self.excluded.loads[airco_id]
        now = time.monotonic()
        away = state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, "")
        if role == "energy":
            if away:
                return
            assert state is not None
            try:
                kwh = float(state.state)
            except ValueError:
                return
            if state.attributes.get("unit_of_measurement") == UnitOfEnergy.WATT_HOUR:
                kwh /= 1000
            load.observe_counter(kwh, now)
        elif role == "climate":
            if away:
                load.observe_climate(None, None, now, source)
                return
            assert state is not None
            action = state.attributes.get("hvac_action")
            load.observe_climate(state.state, None if action is None else str(action), now, source)
        elif role == "meter":
            if away:
                load.observe_meter(None, now)
                return
            assert state is not None
            unit = state.attributes.get("unit_of_measurement")
            kind = meter_kind(unit, state.attributes.get("device_class"))
            load.set_meter(kind)
            if kind is None:
                self.airco_meter_units[airco_id] = None if unit is None else str(unit)
                return
            self.airco_meter_units.pop(airco_id, None)
            load.observe_meter(meter_value(state.state, unit), now)
        elif role == "voltage":
            volts = None if away or state is None else meter_value(state.state, None)
            load.observe_voltage(volts, now)

    async def _restore_aircos(self) -> None:
        data = await self._airco_store.async_load() or {}
        if self.excluded is None:
            return
        keys = {g.key for g in self.airco_groups}
        for airco_id, value in (data.get("power_factor") or {}).items():
            # Per meter group: the stored value of its first air conditioner.
            load = self.excluded.loads.get(airco_id) if airco_id in keys else None
            if load is not None and isinstance(value, int | float):
                load.power_factor = min(max(float(value), 0.6), 1.0)

    async def _save_aircos(self, _now: datetime | None = None) -> None:
        if self.excluded is None:
            return
        factors = {
            g.key: self.excluded.loads[g.key].power_factor for g in self.airco_groups if g.power_entity and g.key in self.excluded.loads
        }
        if factors:
            await self._airco_store.async_save({"power_factor": factors})

    def airco_meter_kinds(self) -> dict[str, str | None]:
        """Per air conditioner what its meter is: ``power``, ``current``, ``bad_unit`` or None."""
        out: dict[str, str | None] = {}
        for airco in self.aircos:
            if not airco.power_entity:
                out[airco.id] = None
            elif airco.id in self.airco_meter_units:
                out[airco.id] = "bad_unit"
            else:
                state = self.hass.states.get(airco.power_entity)
                unit = None if state is None else state.attributes.get("unit_of_measurement")
                out[airco.id] = meter_kind(unit, None if state is None else state.attributes.get("device_class"))
        return out

    @callback
    def _on_p1_changed(self, event: Event[EventStateChangedData]) -> None:
        self._on_p1(event.data["new_state"])

    @callback
    def _on_p1_reported(self, event: Event[EventStateReportedData]) -> None:
        self._on_p1(event.data["new_state"])

    # Two sensors (import and export, as the DSMR integration gives them). One telegram
    # updates both, one after the other: wait a moment so we see the pair, not half of it.
    PAIR_SETTLE = 0.2

    @callback
    def _on_pair_event(self, _event: Event[Any]) -> None:
        if self._pair_pending is None:
            self._pair_pending = async_call_later(self.hass, self.PAIR_SETTLE, self._on_pair_settled)

    @callback
    def _on_pair_settled(self, _now: datetime) -> None:
        self._pair_pending = None
        watts = self._pair_watts()
        if watts is None:
            return
        self._p1_value(watts)
        self.async_step()

    @callback
    def _cancel_pair_pending(self) -> None:
        if self._pair_pending is not None:
            self._pair_pending()
            self._pair_pending = None

    def _pair_watts(self) -> float | None:
        assert self.p1_pair is not None
        imported = _p1_watts(self.hass.states.get(self.p1_pair[0]))
        exported = _p1_watts(self.hass.states.get(self.p1_pair[1]))
        if imported is None or exported is None:
            return None
        return imported - exported

    @property
    def p1_description(self) -> str | None:
        if self.p1_pair:
            return f"{self.p1_pair[0]} - {self.p1_pair[1]}"
        return self.p1_entity

    @callback
    def _on_p1(self, state: State | None) -> None:
        watts = _p1_watts(state)
        if watts is None:
            # A hiccup (unavailable, unknown): the last value holds until p1_stale_after (§7.1).
            if self._p1_gap_since is None:
                self._p1_gap_since = time.monotonic()
            return
        self._p1_value(watts)
        self.async_step()

    def _p1_value(self, watts: float) -> None:
        now = time.monotonic()
        if self._p1_gap_since is not None:
            self.p1_gaps.append((now, now - self._p1_gap_since))
            self._p1_gap_since = None
        self.p1_watts, self.p1_at = watts, now
        self.engine.p1_reported(now, watts)
        phase_watts = self._phase_watts()
        self.grid_history.add(now, watts, phase_watts)
        if self.three_phases:
            self.phase_suggest.phases(now, phase_watts)

    def _phases(self) -> list[PhaseReading]:
        """Current, power and voltage per phase for the grid guard; one phase: the P1 total."""
        watts = self._phase_watts() if self.three_phases else [self.p1_watts]
        out = []
        for index, (current, voltage) in enumerate(zip(self.current_entities, self.voltage_entities, strict=True)):
            out.append(
                PhaseReading(
                    current=_number(self.hass.states.get(current)) if current else None,
                    power=watts[index] if index < len(watts) else None,
                    voltage=_number(self.hass.states.get(voltage)) if voltage else None,
                )
            )
        return out

    def grid_room(self) -> dict[str, Any]:
        """SPEC-zephyr-control Z4: what other loads (ZEPHYR Control) may still use now.

        ``headroom_w``: W more from the grid within the main fuse, the maximum import and the peak
        target, after the house and the batteries as they are now (ZEPHYR lowers grid charging
        first when it gets tight). ``surplus_w``: solar the house does not use (what goes to the
        grid plus what the batteries charge from it), as battery − grid."""
        engine = self.engine
        grid = self.p1_watts
        battery = sum(v.report.ac_exchange for v in self._views() if v.report is not None and v.online)
        peak = engine.peak
        peak_room = peak.room_w(time.time(), grid) if peak.enabled and grid is not None else None
        total, per_phase = headroom(self._phases(), grid, engine.grid_guard.limit_a, engine.settings.max_grid_import, peak_room)
        return {
            "headroom_w": total,
            "phases_w": per_phase,
            "surplus_w": None if grid is None else round(max(0.0, battery - grid)),
            "grid_w": None if grid is None else round(grid),
            "battery_w": round(battery),
            "limits": {
                "fuse_a": engine.grid_guard.fuse_a,
                "margin": engine.grid_guard.margin,
                "max_import_w": engine.settings.max_grid_import,
                "peak_room_w": None if peak_room is None else round(peak_room),
            },
        }

    def _phase_watts(self) -> list[float | None]:
        out: list[float | None] = []
        for power, export in self.phase_entities:
            value = _p1_watts(self.hass.states.get(power)) if power else None
            if value is not None and export:
                back = _p1_watts(self.hass.states.get(export))
                value = None if back is None else value - back
            out.append(value)
        return out

    def p1_gaps_view(self, now: float) -> dict[str, Any]:
        """Short P1 hiccups (invalid state, then a value again), for control.p1_profile."""
        day = [length for at, length in self.p1_gaps if now - at <= 86400]
        return {
            "invalid_1h": len([1 for at, _ in self.p1_gaps if now - at <= 3600]),
            "invalid_24h": len(day),
            "invalid_longest_24h_s": round(max(day), 1) if day else None,
            "invalid_now": self._p1_gap_since is not None,
        }

    @callback
    def _on_tick(self, _now: datetime) -> None:
        self.async_step()  # also when P1 is silent: staleness and timers
        if self._leftover is not None:
            self._check_leftover(time.monotonic())

    # --- after a restart: a command that keeps running (SPEC-planner §7) ----------------

    def watch_leftover(self, reason: str) -> None:
        """After a restart ZEPHYR was live but now waits in shadow mode (``live_off_after_restart``,
        or live control not resumed yet). The sets keep their last command meanwhile (B50: no
        0 W at the stop). Still charging or delivering after a minute → 0 W once, with a melding:
        the live-off that the restart skipped. Not when someone else writes in between."""
        self._leftover = {"reason": reason, "since": time.monotonic(), "seen": {}, "stopped": {}}

    def _check_leftover(self, now: float) -> None:
        watch = self._leftover
        assert watch is not None
        if not self.shadow or now - watch["since"] > LEFTOVER_WATCH_S:
            self._leftover = None  # live again (the engine has it), or long past the restart
            return
        for key in self.writers:
            data = self.runtime.coordinators[key].data
            report = data.report if data and data.online else None
            if report is None or key in watch["stopped"] or self._busy_itself(key):
                continue
            running = report.smart_mode == 1 and (report.input_limit > 0 or report.output_limit > 0)
            limits = (report.input_limit, report.output_limit, report.ac_mode)
            first = watch["seen"].setdefault(key, limits)
            own = self.writers[key].last_limits or self._last_own.get(key)  # handed over, or from the store
            mine = own is not None and (own.get("inputLimit"), own.get("outputLimit")) == (report.input_limit, report.output_limit)
            if not running or first != limits or not mine:
                # Idle, another system writes, or not the last command of ZEPHYR itself (scan #17:
                # a fixed value another system holds is not ZEPHYR's leftover): leave it.
                watch["stopped"][key] = None
                continue
            if now - watch["since"] < LEFTOVER_AFTER_S:
                continue
            watch["stopped"][key] = {"input_limit": report.input_limit, "output_limit": report.output_limit}
            self.hass.async_create_task(self._stop_leftover(key, report.input_limit, report.output_limit, watch["reason"]))

    async def _stop_leftover(self, key: str, charge: int, deliver: int, reason: str) -> None:
        self.engine.counters_record(key, "power", time.monotonic())
        await self.writers[key].send_now(power_command(0, include_ac_mode=False))
        what = f"charging {charge} W" if charge > 0 else f"delivering {deliver} W"
        LOGGER.warning("After the restart set %s still ran its last command (%s) in shadow mode: 0 W", key, what)
        self._log_event("leftover_stopped", set=key, charge=charge, deliver=deliver, reason=reason)
        self.leftover_stopped.append(
            {"time": dt_util.utcnow().isoformat(timespec="seconds"), "set": key, "charge": charge, "deliver": deliver, "reason": reason}
        )
        del self.leftover_stopped[:-10]
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            "leftover_stopped",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="leftover_stopped",
            translation_placeholders={"power": str(charge or deliver)},
        )

    @property
    def previous_mode(self) -> Mode:
        """The mode a fast mode returns to."""
        return self._previous_mode

    @callback
    def async_set_mode(self, mode: Mode) -> None:
        if mode in (Mode.FAST_CHARGE, Mode.FAST_DISCHARGE) and self.engine.mode not in (Mode.FAST_CHARGE, Mode.FAST_DISCHARGE):
            self._previous_mode = self.engine.mode
        changed = mode is not self.engine.mode
        self.engine.set_mode(mode, time.monotonic())
        self._apply_poll_interval()
        if changed and self.runtime.planner is not None:
            self.runtime.planner.async_request("settings")  # §5: recalculate on a mode change
        self.async_step()

    # --- live mode (PLAN-M4b §2.2) ---------------------------------------------

    @property
    def deliberate_grid_charge(self) -> bool:
        """ZEPHYR charges from the grid on purpose now (live only): plan, fast charge or reserve."""
        return not self.shadow and self.engine.deliberate_grid_charge

    def on_cost_quarter(self) -> None:
        """OPEN 2.13, shadow mode: price the grid of the closed quarter for the current system and the
        twin (with that quarter's import and export price), and value the battery content."""
        engine = self.engine
        costs = self.runtime.costs
        if engine.twin_summary() is None or costs is None or not costs.current:
            return
        record = costs.current[-1]
        start, buy, sell = record.get("start"), record.get("buy"), record.get("sell")
        tallies = (
            engine.tally_measured.import_wh,
            engine.tally_measured.export_wh,
            engine.tally_virtual.import_wh,
            engine.tally_virtual.export_wh,
        )
        last, self._twin_cost_at = self._twin_cost_at, (start, tallies)
        if last is None or start == last[0] or buy is None or sell is None:
            return  # the first quarter after a start (no tally to compare with), or not a new one
        d = [(now - before) / 1000 for now, before in zip(tallies, last[1], strict=True)]
        engine.add_twin_cost(d[0] * buy - d[1] * sell, d[2] * buy - d[3] * sell)
        day = str(start)[:10]
        buys = [float(r["buy"]) for r in costs.current if str(r.get("start", ""))[:10] == day and r.get("buy") is not None]
        etas = [e for e in (c.eta("out") for c in (self.runtime.energy.counters.sets.values() if self.runtime.energy else [])) if e]
        eta = sum(etas) / len(etas) if etas else TWIN_VALUE_ETA
        engine.twin_content_value = sum(buys) / len(buys) * eta if buys else None

    def _views(self) -> list[SetView]:
        energy = self.runtime.energy
        counters = energy.counters.sets if energy is not None else {}

        def eta(serial: str, direction: str) -> float | None:
            counter = counters.get(serial)
            return counter.eta(direction) if counter is not None else None

        wall = dt_util.utcnow()

        def calibrating(key: str, c: Any) -> bool:
            online = bool(c.data and c.data.online)
            report = c.data.report if online else None
            return self.set_calibration_watch.update(key, report is not None and report.calibrating, wall, report, online)

        views = [
            SetView(
                key=key,
                number=c.number,
                report=c.data.report if c.data else None,
                calibrating=calibrating(key, c),
                online=bool(c.data and c.data.online),
                capacity_kwh=c.data.capacity.capacity_kwh if c.data and c.data.capacity else 0.0,
                phase=c.phase,
                enabled=c.own.use,
                own_max_charge=c.own.max_charge,
                own_max_deliver=c.own.max_deliver,
                own_min_soc=c.own.min_soc,
                fuse_group=c.own.group,
                cap=self.shortfalls[key].cap() if key in self.shortfalls else None,
                eta_charge=eta(c.serial, "in"),
                eta_deliver=eta(c.serial, "out"),
            )
            for key, c in self.runtime.coordinators.items()
        ]
        self._log_calibration()
        return views

    def _log_calibration(self) -> None:
        """OPDRACHT-kalibratie-duur-vastleggen §4: a set's own calibration begins, goes on or ends."""
        events = self.set_calibration_watch.take_events()
        for event, key, details in events:
            c = self.runtime.coordinators.get(key)
            self._log_event(event, set=c.number if c is not None else None, **details)
        if any(e == "set_calibration_start" or e == "set_calibration_end" for e, _, _ in events):
            self.hass.async_create_task(self._save_writes(), "zephyr: save the calibration periods")

    def _excluded_by(self) -> list[list[str]]:
        """[id, kind] of the consumers kept out of the battery now (OPDRACHT-ui-verbruiker-naam-per-soort §2)."""
        if self.excluded is None:
            return []
        return [[a.id, a.kind] for a in self.aircos if a.id in self.excluded.loads and self.excluded.loads[a.id].active()]

    def calibration_periods(self, key: str) -> list[dict[str, Any]]:
        return list(self.set_calibration_watch.periods.get(key, []))

    def _watch_twin(self, now: float) -> None:
        """Shadow mode, every 10 min: the twin drains the sets' own use, and a drifting twin is logged (§A)."""
        if now - self._twin_checked < 600:
            return
        self._twin_checked = now
        costs = self.runtime.costs
        if costs is not None:
            try:
                self.engine.twin_self_use_w = float(costs.self_use_w()[0] or 0.0)
            except Exception:  # never let a missing estimate stop the controller
                self.engine.twin_self_use_w = 0.0
        summary = self.engine.twin_summary() or {}
        for item in summary.get("sets") or []:
            drift = item.get("drift_pct_per_h")
            if drift is not None and abs(drift) > TWIN_DRIFT_LOG and now - self._twin_drift_logged.get(item.get("set"), -1e9) > 3600:
                self._twin_drift_logged[item.get("set")] = now
                self._log_event("twin_drift", set=item.get("set"), drift_pct_per_h=drift)

    def _watch_starts(self, now: float) -> None:
        """OPDRACHT-SPOED-live-800plus-starts §3: a repair issue above 3 failed starts in the last
        hour (all sets together); gone again when it is 3 or fewer."""
        if now - self._starts_checked < 30:
            return
        self._starts_checked = now
        failed = self.engine.distributor.failed_last_hour(now)
        total = sum(failed.values())
        if total > START_FAILURES_ISSUE:
            numbers = sorted(c.number for key, c in self.runtime.coordinators.items() if key in failed)
            if not self._starts_issue:
                LOGGER.warning("%s failed starts of the sets in the last hour", total)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_START_FAILURES,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_START_FAILURES,
                translation_placeholders={"count": str(total), "sets": ", ".join(str(n) for n in numbers)},
            )
            self._starts_issue = True
        elif self._starts_issue:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_START_FAILURES)
            self._starts_issue = False

    def _watch_shortfalls(self, now: float) -> None:
        """Every new report: does the set do less than its own limit (heat)? Log start and end."""
        s = self.engine.settings
        for key, c in self.runtime.coordinators.items():
            report = c.data.report if c.data and c.data.online else None
            if report is None or self._shortfall_seen.get(key) == report.timestamp:
                continue
            self._shortfall_seen[key] = report.timestamp
            self.phase_suggest.report(key, now, report.ac_exchange)
            watch = self.shortfalls.setdefault(key, ShortfallWatch())
            watch.update(sample_from(report, now, dt_util.utcnow().isoformat(timespec="seconds"), s.min_soc, s.max_soc))
            for kind, period in (("start", watch.started), ("end", watch.ended)):
                if period is not None:
                    info = period.as_dict()
                    self._log_event(
                        "shortfall",
                        set=c.number,
                        phase=kind,
                        direction=info["direction"],
                        limit_w=info["limit_w"],
                        low_w=info["low_w"],
                        mean_w=info["mean_w"],
                        soc=info["soc_end"],
                        inv_temp_c=info["inv_temp_max_c"],
                        pack_temp_c=info["pack_temp_max_c"],
                        cause=info["cause"],
                    )
            if watch.became_stuck is not None:
                p = watch.became_stuck
                # §2.5: to judge later whether "full battery + start from standby" is the pattern.
                self._log_event(
                    "shortfall",
                    set=c.number,
                    phase="stuck",
                    measured_w=round(p.sum_w / max(p.count, 1)),
                    asked_w=None if p.asked_w is None else round(p.asked_w),
                    soc=report.soc,
                    max_soc=s.max_soc,
                    from_standby=p.from_standby,
                    packs=p.packs_start,
                )
            self._notify_stuck(key, c, watch, report, now)

    STUCK_NOTIFY_S: Final = 600.0

    def _notify_stuck(self, key: str, c: Any, watch: ShortfallWatch, report: Any, now: float) -> None:
        """OPDRACHT-set-hangt-tekort-en-herstart §2.2: after 10 min ``stuck`` a notification in HA;
        it goes away when the period ends (the set does what it is asked again)."""
        p = watch.period
        notification_id = f"{DOMAIN}_stuck_{key}"
        if p is None or not p.stuck:
            if key in self._stuck_notified:
                self._stuck_notified.discard(key)
                persistent_notification.async_dismiss(self.hass, notification_id)
            return
        if key in self._stuck_notified or now - p.start_at < self.STUCK_NOTIFY_S:
            return
        self._stuck_notified.add(key)
        measured = report.output_home_power if p.direction < 0 else report.grid_input_power
        values = {
            "name": c.display_name,
            "min": round((now - p.start_at) / 60),
            "w": round(measured),
            "asked": round(p.asked_w or p.limit_w),
        }
        if self.hass.config.language.startswith("nl"):
            title = "ZEPHYR: set lijkt vast te zitten"
            text = (
                "{name} {verb} al {min} min {w} W terwijl ZEPHYR {asked} W vraagt. De set lijkt vast te zitten. "
                "Herstart de set: uit met de knop (6 s), 3 minuten wachten, weer aan."
            ).format(verb="levert" if p.direction < 0 else "laadt", **values)
        else:
            title = "ZEPHYR: set seems stuck"
            text = (
                "{name} has been {verb} {w} W for {min} min while ZEPHYR asks {asked} W. The set seems stuck. "
                "Restart the set: off with the button (6 s), wait 3 minutes, on again."
            ).format(verb="delivering" if p.direction < 0 else "charging", **values)
        persistent_notification.async_create(self.hass, text, title=title, notification_id=notification_id)
        self._log_event("shortfall", set=c.number, phase="notified", **{k: v for k, v in values.items() if k != "name"})

    # --- off-grid socket (OPDRACHT-offgrid-stopcontact, OPDRACHT-offgrid-paneel-data) -------

    OFFGRID_CHECK_S: Final = 15.0
    OFFGRID_TRIES: Final = 2
    OFFGRID_MODES: Final = {0: "on", 1: "eco", 2: "off"}

    async def async_set_offgrid(self, key: str, mode: str) -> str | None:
        """The user switches the off-grid socket ``on`` or ``off``; None when written, else why not
        (``shadow``: ZEPHYR writes nothing; ``not_supported``: offline or no socket)."""
        coordinator = self.runtime.coordinators.get(key)
        data = coordinator.data if coordinator is not None else None
        report = data.report if data is not None and data.online else None
        if report is None or report.grid_off_mode is None or key not in self.writers:
            return "not_supported"
        if self.shadow:
            self._log_event("offgrid", set=coordinator.number if coordinator else None, mode=mode, written=False, why="shadow")
            return "shadow"
        state = self.offgrid.setdefault(key, {"writes": 0})
        state.update({"wanted": GRID_OFF_ON if mode == "on" else GRID_OFF_OFF, "pending": mode, "tries": 0, "failed_at": None})
        await self._offgrid_write(key)
        return None

    async def _offgrid_write(self, key: str) -> None:
        state = self.offgrid[key]
        props = offgrid_command(state["wanted"] == GRID_OFF_ON)
        ok = await self.writers[key].send_now(props)
        state["tries"] += 1
        state["writes"] += 1
        state["last_write"] = {"at": dt_util.utcnow().isoformat(timespec="seconds"), "value": state["wanted"], "sent": ok}
        if ok:
            self._count_written(key, ["offgrid"])  # in flash, probably: counted as such (B33)
        self._log_event("offgrid", set=self.runtime.coordinators[key].number, mode=state["pending"], written=ok, attempt=state["tries"])
        async_call_later(self.hass, self.OFFGRID_CHECK_S, partial(self._offgrid_check, key))

    @callback
    def _offgrid_check(self, key: str, _now: Any) -> None:
        state = self.offgrid.get(key)
        if state is None or state.get("pending") is None:
            return
        data = self.runtime.coordinators[key].data
        report = data.report if data is not None else None
        if report is not None and report.grid_off_mode == state["wanted"]:
            state["pending"] = None
            return
        if state["tries"] < self.OFFGRID_TRIES:
            self.hass.async_create_task(self._offgrid_write(key), "zephyr: off-grid socket again")
            return
        state["pending"] = None
        state["failed_at"] = dt_util.utcnow().isoformat(timespec="seconds")
        state["failed_mode"] = None if report is None else report.grid_off_mode
        self._log_event("offgrid_failed", set=self.runtime.coordinators[key].number, wanted=state["wanted"])

    def offgrid_view(self, key: str) -> dict[str, Any] | None:
        """For zephyr/sets: the socket as the set reports it; None when the set has none."""
        coordinator = self.runtime.coordinators.get(key)
        data = coordinator.data if coordinator is not None else None
        report = data.report if data is not None else None
        if report is None or report.grid_off_mode is None:
            return None
        state = self.offgrid.get(key, {})
        failed_at = state.get("failed_at")
        if failed_at is not None and report.grid_off_mode != state.get("failed_mode"):
            failed_at = state["failed_at"] = None  # the set reported another mode itself (the app)
        return {
            "mode": self.OFFGRID_MODES.get(report.grid_off_mode, str(report.grid_off_mode)),
            "power_w": round(report.offgrid_power) if report.offgrid_power is not None else None,
            "pending": state.get("pending"),
            "failed_at": failed_at,
            "shadow": self.shadow,
        }

    def offgrid_diagnostics(self) -> dict[str, Any]:
        return {
            str(self.runtime.coordinators[key].number): {
                "reported": (self.offgrid_view(key) or {}).get("mode"),
                **{k: v for k, v in state.items() if k in ("writes", "last_write", "failed_at", "pending")},
            }
            for key, state in self.offgrid.items()
            if key in self.runtime.coordinators
        }

    def shortfall_view(self, key: str) -> dict[str, Any] | None:
        watch = self.shortfalls.get(key)
        return None if watch is None else watch.view(time.monotonic())

    def live_blockers(self, fresh: bool = False) -> list[str]:
        """Why live cannot start now. ``fresh`` looks in the device registry again (scan #6);
        otherwise the last look is used, as the panel and the switch ask for this often."""
        """Why live control cannot start now (empty: it can)."""
        reasons: list[str] = []
        if not (self.p1_pair or self.p1_entity):
            reasons.append("no P1 sensor chosen")
        elif self.result is None or not self.result.p1_ok:
            reasons.append("P1 is not reporting")
        if not self.runtime.coordinators:
            reasons.append("no sets")
        for c in self.runtime.coordinators.values():
            data = c.data
            if data is None or not data.online or data.report is None:
                reasons.append(f"set {c.number} is offline")
            elif data.serial_mismatch:
                reasons.append(f"set {c.number} reports a different serial number")
            elif data.report.fault:
                reasons.append(f"set {c.number} reports an error")
        if self._test_task is not None and not self._test_task.done():
            reasons.append("a write test is running")
        elsewhere = self.runtime.elsewhere
        if elsewhere is not None and fresh:
            elsewhere.check()
        for found in elsewhere.found if elsewhere is not None else []:
            reasons.append(f"set {found['set']} is also in {found['integration']}")
        now = time.monotonic()
        for key, at in self.foreign_in_shadow.items():
            coordinator = self.runtime.coordinators.get(key)
            if coordinator is not None and now - at <= self.FOREIGN_BEFORE_LIVE:
                # No seconds in the text: the blockers are a state attribute of the live switch,
                # and a text that changes every step wrote that state at every P1 reading.
                reasons.append(f"set {coordinator.number} is controlled by another system")
        return reasons

    async def async_set_live(self, live: bool, reason: str = "user") -> None:
        if live == (not self.shadow):
            return
        now = time.monotonic()
        if live:
            blockers = self.live_blockers(fresh=True)
            if blockers:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="live_not_possible",
                    translation_placeholders={"reasons": "; ".join(blockers)},
                )
            ir.async_delete_issue(self.hass, DOMAIN, "second_controller")
            ir.async_delete_issue(self.hass, DOMAIN, "leftover_stopped")
            self._foreign.clear()
            self._foreign_seen.clear()
            for writer in self.writers.values():
                writer.last_props = None
                writer.last_at = None
                writer.last_limits = None
                writer.limits_at = None
            self.engine.set_live(True, now, self._views())
            self.shadow = False
            self.live_since = now
            LOGGER.info("ZEPHYR now controls the sets")
        else:
            self.shadow = True
            self.live_since = None
            self.engine.set_live(False, now, self._views())
            # Once 0 W in RAM, then nothing more: the current system can take over (PLAN-M4b §4).
            await self._all_to_zero()
            LOGGER.info("ZEPHYR back in shadow mode")
        self._log_event("live" if live else "shadow")
        if live:
            # OPDRACHT-herstart-standby §1.2.4: what each set did when live began (by set number).
            self.note_live("live", reason, adopted=self.adopted_view()["adopted"])
        else:
            self.note_live("shadow", reason)
        self.async_step()

    def adopted_view(self) -> dict[str, dict[str, str | None]]:
        """Per set number: the state taken over when live began, and its first command (None: none)."""
        number = {key: str(c.number) for key, c in self.runtime.coordinators.items()}
        engine = self.engine
        return {
            "adopted": {number.get(k, "?"): v for k, v in engine.adopted.items()},
            "first_command": {number.get(k, "?"): engine.first_commands.get(k) for k in engine.adopted},
        }

    # --- why live started or stopped, kept over restarts -----------------------------

    def note_live(self, event: str, reason: str, **details: Any) -> None:
        """Record a switch between live and shadow (or a failed resume) and save it."""
        self.live_history.append({"time": dt_util.utcnow().isoformat(timespec="seconds"), "event": event, "reason": reason, **details})
        self.hass.async_create_task(self._save_live_history(), "zephyr: save the live history")

    @property
    def last_shadow(self) -> dict[str, Any] | None:
        """The last time live control stopped, with the reason."""
        return next((e for e in reversed(self.live_history) if e["event"] == "shadow"), None)

    async def _restore_live_history(self) -> None:
        data = await self._live_store.async_load()
        old = [e for e in (data or {}).get("history", []) if isinstance(e, dict) and "event" in e]
        new = list(self.live_history)
        self.live_history.clear()
        self.live_history.extend(old + new)

    async def _save_live_history(self) -> None:
        await self._live_store.async_save({"history": list(self.live_history)})

    async def _all_to_zero(self) -> None:
        keys = [key for key in self.writers if self._online(key) and not self._busy_itself(key)]
        now = time.monotonic()
        for key in keys:
            self.engine.counters_record(key, "power", now)
        await asyncio.gather(*(self.writers[key].send_now(power_command(0, include_ac_mode=False)) for key in keys))

    def _busy_itself(self, key: str) -> bool:
        """The set calibrates itself or is in bypass: ZEPHYR leaves it alone (SPEC-basis §8)."""
        data = self.runtime.coordinators[key].data
        report = data.report if data else None
        return bool(report and (report.calibrating or report.bypass))

    def _online(self, key: str) -> bool:
        data = self.runtime.coordinators[key].data
        return bool(data and data.online)

    async def _on_stop(self, _event: Event) -> None:
        if not self.shadow:
            # Home Assistant stops (restart or shutdown): the sets keep their last command and
            # ZEPHYR takes over again after the start (B35, B47). 0 W would open the relay and
            # draw from the grid meanwhile; at a power cut there is no time to send it anyway.
            LOGGER.info("Home Assistant stops: the sets keep their last command")
            reason = "ha_restart" if self.hass.exit_code == RESTART_EXIT_CODE else "ha_stop"
            self.live_history.append({"time": dt_util.utcnow().isoformat(timespec="seconds"), "event": "restart", "reason": reason})
        await self._save_zero()
        await self._save_aircos()
        await self._save_writes()
        await self._save_peak()
        await self.log_file.async_flush()
        await self._save_live_history()

    def _count_written(self, key: str, kinds: list[str]) -> None:
        now = time.monotonic()
        for kind in kinds:
            self.engine.counters_record(key, kind, now)

    def _count_superseded(self, key: str, kinds: list[str]) -> None:
        self.engine.counters_record(key, "superseded", time.monotonic())

    async def _restore_writes(self) -> None:
        try:
            data = dict(await self._writes_store.async_load() or {})
        finally:
            # Only now may it be written: a save before the read would be what the read returns
            # (HA's Store hands back a pending write) and overwrite the file with a fresh start.
            self._writes_restored = True
        last = data.pop(LAST_LIMITS_KEY, None)
        self._restore_p1_quality(data.pop(P1_QUALITY_KEY, None))
        self._restore_shortfalls(data.pop(SHORTFALL_KEY, None))
        self.set_calibration_watch.restore(data.pop(CALIBRATION_KEY, None))
        if isinstance(last, Mapping):
            self._last_own = {str(k): dict(v) for k, v in last.items() if isinstance(v, Mapping)}
        self.engine.counters_restore(data, time.monotonic(), time.time())

    def _restore_shortfalls(self, stored: Any) -> None:
        """The shortfall periods per set (§2.4 needs three; a restart should not lose them)."""
        if not isinstance(stored, Mapping):
            return
        now, wall = time.monotonic(), time.time()
        for key, items in stored.items():
            watch = ShortfallWatch()
            watch.restore(items, now, wall)
            current = self.shortfalls.get(str(key))
            if current is not None:  # a period began before the store was read: keep it after the old ones
                watch.periods.extend(current.periods)
                watch.period = current.period
            self.shortfalls[str(key)] = watch

    def _restore_p1_quality(self, stored: Any) -> None:
        """The P1 quality counters (``stale_24h``, ``invalid_24h``) over a restart (OPDRACHT-herstart-standby, klein punt)."""
        if not isinstance(stored, Mapping):
            return
        now, wall = time.monotonic(), time.time()
        self.engine.stale_restore([t for t in stored.get("stale") or [] if isinstance(t, int | float)], now, wall)
        self.engine.probes_restore(stored.get("probes") or [], now, wall)
        for item in stored.get("gaps") or []:
            if isinstance(item, list | tuple) and len(item) == 2:
                at = now - (wall - float(item[0]))
                if now - at <= 86400:
                    self.p1_gaps.append((at, float(item[1])))

    async def _save_writes(self, _now: datetime | None = None) -> None:
        if not self._writes_restored:
            return
        last = {key: dict(w.last_limits) for key, w in self.writers.items() if w.last_limits is not None}
        # Scan #17: the last own limits per set, so after a restart only ZEPHYR's own command is stopped.
        now, wall = time.monotonic(), time.time()
        p1 = {
            "stale": self.engine.stale_export(now, wall),
            "probes": self.engine.probes_export(now, wall),
            "gaps": [[round(wall - (now - at), 1), length] for at, length in self.p1_gaps if now - at <= 86400],
        }
        shortfall = {key: w.export(now, wall) for key, w in self.shortfalls.items() if w.periods or w.period is not None}
        data = {
            **self.engine.counters_export(now, wall),
            LAST_LIMITS_KEY: {**self._last_own, **last},
            P1_QUALITY_KEY: p1,
            SHORTFALL_KEY: shortfall,
            CALIBRATION_KEY: self.set_calibration_watch.export(),
        }
        await self._writes_store.async_save(data)

    async def _restore_zero(self) -> None:
        data = await self._zero_store.async_load()
        if self.zero.day is None or not self.zero.buckets:
            self.zero.restore(data, dt_util.now().date())

    async def _save_zero(self, _now: datetime | None = None) -> None:
        if self.zero.day is not None:
            await self._zero_store.async_save(self.zero.as_dict())

    def _zero_step(self, now: float, result: StepResult, excluded: float) -> None:
        """Feed the zero score: steering only when live and regulating the meter (core/stroom.py)."""
        local = dt_util.now()
        steering = not self.shadow and result.reason.code.value in ZERO_REASONS and result.grid_power is not None
        grid = result.grid_power
        target = 0.0 if grid is None else exclusion_for_controller(excluded, grid, result.battery_power or 0.0)
        deviation = None if grid is None else grid - target
        self.regulation.add(now, grid, target, result.setpoint, result.battery_power, steering)
        seconds = local.hour * 3600 + local.minute * 60 + local.second + local.microsecond / 1e6
        self.zero.add(now, local.date(), seconds, steering, deviation)

    # --- write test (PLAN-M4b §2.8) ---------------------------------------------

    async def async_test_command(self, power: int, duration: float) -> None:
        if not self.shadow:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="test_live")
        if self.engine.mode is not Mode.STANDBY:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="test_not_standby")
        if self.small_power.running is not None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="small_power_busy")
        if self._test_task is not None and not self._test_task.done():
            self._test_task.cancel()
            await asyncio.wait([self._test_task])
        self._test_task = self.hass.async_create_background_task(self._run_test(int(power), float(duration)), "zephyr write test")

    async def _run_test(self, power: int, duration: float) -> None:
        self.test = {
            "power": power,
            "duration": duration,
            "started": dt_util.utcnow().isoformat(timespec="seconds"),
            "p1_before": None if self.result is None or self.result.grid_power is None else round(self.result.grid_power),
            "reports": [],
        }
        self._test_started = time.monotonic()
        self._test_seen = {}
        try:
            if power != 0:
                for key, writer in self.writers.items():
                    data = self.runtime.coordinators[key].data
                    if not self._online(key) or data is None or data.report is None:
                        continue
                    r = data.report
                    await writer.send_now(
                        power_command(power, include_ac_mode=True, charge_max=r.charge_max_limit, deliver_max=r.inverse_max_power)
                    )
                    self.engine.counters_record(key, "power", time.monotonic())
                self._log_event("test", power=power)
                steps = max(1, math.ceil(duration / 2))
                for _ in range(steps):  # counted, not clocked: robust against clock jumps
                    await asyncio.sleep(duration / steps)
                    self._record_test_reports()
        except asyncio.CancelledError:
            pass
        finally:
            for key, writer in self.writers.items():
                if self._online(key):
                    await writer.send_now(standby_command())
                    self.engine.counters_record(key, "test", time.monotonic())
            self._log_event("test_end")
            if self.test is not None:
                self.test["finished"] = dt_util.utcnow().isoformat(timespec="seconds")
                if power != 0:
                    self.tests.append({"started": self.test["started"], "duration": duration, **summarize(self.test)})
            self.async_step()

    # --- measurement of the own use (V16) ----------------------------------------------

    def self_use_blocked(self) -> str | None:
        """Why the measurement cannot start now: ``live``, ``mode``, ``busy``, ``no_sets``; None = it can."""
        if not self.shadow:
            return "live"
        if self.engine.mode is not Mode.STANDBY:
            return "mode"
        if (
            (self._test_task is not None and not self._test_task.done())
            or self.self_use is not None
            or self.small_power.running is not None
        ):
            return "busy"
        if not any(self._online(key) for key in self.writers):
            return "no_sets"
        return None

    def self_use_view(self) -> dict[str, Any]:
        running = self.self_use
        now = time.monotonic()
        return {
            "shadow": self.shadow,
            "blocked": self.self_use_blocked(),
            "running": None
            if running is None
            else {
                "phase": running.phase,
                "minutes": running.minutes,
                "started": running.started,
                "phase_left_s": max(0, round(running.minutes * 60 - (now - running.phase_start))),
            },
            "last": self.self_use_last,
            # OPDRACHT-herstart-standby §3.2.2: the estimate from the energy balance, and what the
            # planner and the balance use (``source``: measured, estimated or none).
            **self._self_use_estimate(),
        }

    def _self_use_estimate(self) -> dict[str, Any]:
        costs = self.runtime.costs
        if costs is None:
            return {"estimated_w": None, "estimate_days": [], "used_w": 0.0, "source": "none"}
        used, source = costs.self_use_w()
        return {
            "estimated_w": costs.self_use.get("estimated_w"),
            "estimate_days": costs.self_use.get("days", []),
            "estimate_reason": costs.self_use.get("reason"),
            "method": costs.self_use.get("method", "none"),
            "anchors_w": costs.self_use.get("anchors_w"),
            "days_w": costs.self_use.get("days_w"),
            "periods": costs.self_use.get("periods", []),
            "used_w": used,
            "source": source,
        }

    async def async_self_use_start(self, minutes: int = DEFAULT_MINUTES) -> str | None:
        """Start the measurement (two phases of ``minutes``); returns why not, or None."""
        blocked = self.self_use_blocked()
        if blocked is not None:
            return blocked
        minutes = min(max(int(minutes), MIN_MINUTES), MAX_MINUTES)
        self.self_use = Measurement(minutes, dt_util.utcnow().isoformat(timespec="seconds"))
        self._self_use_task = self.hass.async_create_background_task(self._run_self_use(), "zephyr own-use measurement")
        self._log_event("self_use_start", minutes=minutes)
        return None

    async def async_self_use_stop(self) -> None:
        if self.self_use is not None:
            self.self_use.stopped = self.self_use.stopped or "user"
        if self._self_use_task is not None and not self._self_use_task.done():
            self._self_use_task.cancel()
            await asyncio.wait([self._self_use_task])

    def _self_use_snapshots(self, now: float) -> dict[str, Any]:
        energy = self.runtime.energy
        out = {}
        for key, coordinator in self.runtime.coordinators.items():
            counter = energy.counters.sets.get(coordinator.serial) if energy is not None else None
            if counter is not None:
                out[key] = snapshot(now, counter.kwh, counter.pack_kwh)
        return out

    def _self_use_stop_reason(self, offline_since: dict[str, float], now: float) -> str | None:
        if not self.shadow:
            return "live"
        if self.engine.mode is not Mode.STANDBY:
            return "mode"
        for key, coordinator in self.runtime.coordinators.items():
            data = coordinator.data
            if data is None or not data.online or data.report is None:
                offline_since.setdefault(key, now)
                if now - offline_since[key] > OFFLINE_STOP_S:
                    return "offline"
                continue
            offline_since.pop(key, None)
            if (data.report.solar_power or 0.0) > SOLAR_STOP_W:
                return "solar"
        return None

    async def _run_self_use(self) -> None:
        measurement = self.self_use
        assert measurement is not None
        offline_since: dict[str, float] = {}
        try:
            for phase in PHASES:
                measurement.phase = phase
                for key, writer in self.writers.items():
                    if self._online(key):
                        command = standby_command() if phase == "standby" else power_command(0, include_ac_mode=False)
                        await writer.send_now(command)
                        self.engine.counters_record(key, "standby" if phase == "standby" else "power", time.monotonic())
                await _sleep(30)  # let the set settle in the new state before counting
                measurement.phase_start = time.monotonic()
                measurement.starts = self._self_use_snapshots(measurement.phase_start)
                end = measurement.phase_start + measurement.minutes * 60
                last_refresh = time.monotonic()
                while time.monotonic() < end:
                    await _sleep(min(10.0, max(end - time.monotonic(), 0.0)))
                    reason = self._self_use_stop_reason(offline_since, time.monotonic())
                    if reason is not None:
                        measurement.stopped = reason
                        return
                    if phase == "awake" and time.monotonic() - last_refresh >= 50:
                        # Keep it awake: the same 0 W in RAM now and then.
                        for key, writer in self.writers.items():
                            if self._online(key):
                                await writer.send_now(power_command(0, include_ac_mode=False))
                        last_refresh = time.monotonic()
                ends = self._self_use_snapshots(time.monotonic())
                for key, start in measurement.starts.items():
                    if key in ends:
                        measurement.results.setdefault(key, {})[phase] = phase_watts(start, ends[key])
            measurement.finished = dt_util.utcnow().isoformat(timespec="seconds")
        except asyncio.CancelledError:
            measurement.stopped = measurement.stopped or "restart"
        finally:
            for key, writer in self.writers.items():
                if self._online(key):
                    try:
                        await writer.send_now(standby_command())
                    except Exception:
                        LOGGER.debug("Own-use measurement: standby after it failed", exc_info=True)
            summary = measurement.summary()
            if summary["complete"] or self.self_use_last is None:
                self.self_use_last = summary
                try:
                    await self._self_use_store.async_save(summary)
                except Exception:
                    LOGGER.debug("Own-use measurement not saved", exc_info=True)
            elif not summary["complete"]:
                self.self_use_last = {**self.self_use_last, "last_attempt": {"started": summary["started"], "stopped": summary["stopped"]}}
            self._log_event("self_use_end", stopped=summary["stopped"])
            self.self_use = None
            self.async_step()

    async def _restore_self_use(self) -> None:
        data = await self._self_use_store.async_load()
        if isinstance(data, dict) and self.self_use_last is None:
            if data.get("complete") and all(_measured_nothing(s) for s in (data.get("sets") or {}).values()):
                # Stored before 0.8.223: a measurement of only zeros counted as complete (§3.2.1).
                data = {**data, "complete": False, "reason": "no_data"}
            self.self_use_last = data

    def _record_test_reports(self) -> None:
        if self.test is None:
            return
        t = round(time.monotonic() - self._test_started, 1)
        p1 = None if self.result is None or self.result.grid_power is None else round(self.result.grid_power)
        for key, c in self.runtime.coordinators.items():
            r = c.data.report if c.data else None
            if r is None:
                continue
            if r.timestamp is not None and self._test_seen.get(key) == r.timestamp:
                continue  # the same report again: no new sample
            self._test_seen[key] = r.timestamp
            self.test["reports"].append(
                {
                    "t": t,
                    "set": c.number,
                    "ts": r.timestamp,
                    "battery": round(r.battery_power_ac),
                    # OPDRACHT-offgrid-niet-als-laden: what the P1 sees, and the off-grid socket.
                    "ac_exchange": round(r.ac_exchange),
                    "offgrid_power": round(r.offgrid_power),
                    "home": round(r.output_home_power),
                    "grid_in": round(r.grid_input_power),
                    "dc": round(sum(p.power for p in r.packs)),
                    "soc": r.soc,
                    "p1": p1,
                    "smartMode": r.smart_mode,
                    "acMode": None if r.ac_mode is None else int(r.ac_mode),
                    "inputLimit": r.input_limit,
                    "outputLimit": r.output_limit,
                }
            )
        del self.test["reports"][:-200]

    def log_max_limit(self, number: int, details: dict[str, list[int | None]]) -> None:
        """A set's maximum changed by another system (OPDRACHT-setgrenzen-melding §1): a log line."""
        self._log_event("max_limit", set=number, **details)

    def log_packs(self, number: int, details: dict[str, list[Any]]) -> None:
        """A pack added to or removed from a set: a log line with the count and the capacity."""
        self._log_event("packs", set=number, **details)

    def _log_event(self, event: str, **extra: Any) -> None:
        self.log_file.add({"time": dt_util.utcnow().isoformat(timespec="seconds"), "event": event, **extra})

    # --- the step ---------------------------------------------------------------

    @callback
    def async_step(self) -> None:
        now = time.monotonic()
        if self.shadow:
            self._watch_limits_in_shadow(now)
            self._watch_twin(now)
        self._watch_shortfalls(now)
        self._watch_starts(now)
        views = self._views()
        plan_action = None
        plan_idle = False
        planner = self.runtime.planner
        if self.engine.mode is Mode.FORECAST and planner is not None:
            plan_action = planner.action_at(dt_util.utcnow())
            plan_idle = plan_action is not None and planner.idle_at(dt_util.utcnow())
        self._sample_power_share(now)
        excluded = self.excluded.power(now) if self.excluded is not None else 0.0
        self._track_peaks()
        self._read_meter_peak()
        curtail = self.runtime.curtail
        self.engine.count_commands = self.shadow  # live: counted once the set accepted the write
        result = self.engine.step(
            now,
            views,
            discharge_blocked=self.calibration_rest,
            plan_action=plan_action,
            excluded_load=excluded,
            export_blocked=curtail.export_blocked if curtail is not None else None,
            phases=self._phases(),
            report_age=self._report_age(now),
        )
        self._log_probe()
        if not self.shadow:
            self._check_reports(now)
        if not self.shadow:
            for command in result.commands:
                writer = self.writers.get(command.key)
                if writer is not None:
                    writer.send(command.props, command.kinds)
        if result.mode_finished:
            LOGGER.debug("Fast mode finished, back to %s", self._previous_mode)
            self.engine.set_mode(self._previous_mode, now)
        previous = self.result
        self.result = result
        for event in self.engine.aligner.take_events():
            # OPDRACHT-niet-uit-accu-sync-met-p1 §4: a start or stop of the excluded load, its
            # base and how far the meter and the P1 were apart.
            self._log_event(event.pop("event"), **event)
        self.idle_small.add(time.monotonic(), result.reason.code.value == "idle_small", result.grid_power)
        self.plan_execution.add(dt_util.utcnow(), None if plan_action is None else plan_action.value, result.reason.code.value, plan_idle)
        for key, target in result.targets.items():
            coordinator = self.runtime.coordinators.get(key)
            if coordinator is not None:
                coordinator.zephyr_w = target
        self._zero_step(now, result, excluded)
        report = self._report_info(now)
        if result.commands:
            self._watch_reports_until = now + WATCH_REPORTS_FOR
        changed = result.commands or previous is None or (previous.setpoint, previous.reason) != (result.setpoint, result.reason)
        # After a command, also every new report of the sets for a while: how fast they follow.
        watching = now < self._watch_reports_until and report.get("ac") != self._last_logged_ac
        if changed or watching:
            self._last_logged_ac = report.get("ac")
            p1 = None if result.grid_power is None else round(result.grid_power)
            mode = result.mode.value
            log_mode = mode != self._last_logged_mode
            self._last_logged_mode = mode
            commands = [{"set": self.runtime.coordinators[c.key].number, "kind": c.kind, **c.props} for c in result.commands]
            self.log_file.add(
                {
                    "time": dt_util.utcnow().isoformat(timespec="seconds"),
                    # Compact (diagnostics option B, 7-12): the mode only when it changed, no
                    # empty commands, params without what the line already says, report ages
                    # only when old. ``events_from_log`` fills them back in.
                    **({"mode": mode} if log_mode else {}),
                    "p1": p1,
                    "battery": None if result.battery_power is None else round(result.battery_power),
                    **(
                        {
                            "p1_measured": None if result.measured_grid_power is None else round(result.measured_grid_power),
                            "battery_real": round(sum(v.report.ac_exchange for v in views if v.report and v.online)),
                            **(self.engine.twin_alignment(now) or {}),
                            **({"soc_twin": round(soc, 1)} if (soc := self.engine.twin_soc()) is not None else {}),
                        }
                        if self.engine.twin_enabled
                        else {}
                    ),
                    "setpoint": result.setpoint,
                    "reason": result.reason.code.value,
                    **({"reason_params": params} if (params := compact_params(result.reason.params, result.setpoint, p1)) else {}),
                    **({"excluded": round(self.engine.excluded_now)} if self.engine.excluded_now else {}),
                    # OPDRACHT-niet-uit-accu-sync-met-p1 §4: the meter as given next to what was used.
                    **(
                        {"excluded_raw": round(self.engine.excluded_raw)}
                        if self.engine.excluded_raw and round(self.engine.excluded_raw) != round(self.engine.excluded_now)
                        else {}
                    ),
                    **({"excluded_by": self._excluded_by()} if self.engine.excluded_now else {}),
                    **({"commands": commands, "sent": not self.shadow} if commands else {}),
                    **report,
                    **({} if changed else {"report_only": True}),
                }
            )
        for listener in list(self._listeners):
            listener()

    def _report_age(self, now: float) -> float | None:
        """s since the oldest last good read of the sets (for the P1 probe: the sets' side is fresh)."""
        ages = [now - c.health.last_success for c in self.runtime.coordinators.values() if c.health.last_success is not None]
        return max(ages) if ages else None

    def _log_probe(self) -> None:
        """OPDRACHT-p1-stil-in-balans: a probe resolved by this engine in the log, with its result.

        §2.5: probes restored after a restart are counted but not logged again."""
        seq = self.engine.probe_seq
        if seq != self._logged_probe_seq and self.engine._probes:
            self._logged_probe_seq = seq
            extra = {"fixed": True} if self.engine.last_probe_fixed else {}
            self._log_event("p1_probe", result=self.engine._probes[-1][1], step=self.engine.settings.p1_probe_step, **extra)

    def _report_info(self, now: float) -> dict[str, Any]:
        """Per decision: what the sets report on the AC side and how old that is.

        ``report_age_s``: since the last good read; ``content_age_s``: since the report's
        content last changed (a read can bring the same values again). Seen 28-11: the
        reported power stayed for up to 37 s after a command while P1 had already moved.
        """
        grid_in = home_out = 0
        calibrating: list[int] = []
        read_age: float | None = None
        content_age: float | None = None
        for coordinator in self.runtime.coordinators.values():
            data = coordinator.data
            if data is None or data.report is None or not data.online:
                continue
            grid_in += round(data.report.grid_input_power)
            home_out += round(data.report.output_home_power)
            calibrating.append(int(data.report.calibrating))
            if coordinator.health.last_success is not None:
                age = now - coordinator.health.last_success
                read_age = age if read_age is None else max(read_age, age)
            if coordinator.report_changed_at is not None:
                age = now - coordinator.report_changed_at
                content_age = age if content_age is None else max(content_age, age)
        return {
            "ac": [grid_in, home_out],
            # Only when old (diagnostics option B): a fresh report is the normal case.
            **({"report_age_s": round(read_age, 1)} if read_age is not None and read_age >= AGE_LOGGED_S else {}),
            **({"content_age_s": round(content_age, 1)} if content_age is not None and content_age >= AGE_LOGGED_S else {}),
            # socStatus per set, only when one calibrates (6-12: was the set calibrating while stuck?)
            **({"soc_status": calibrating} if any(calibrating) else {}),
        }

    @staticmethod
    def _reported(views: list[SetView], kind: str) -> list[int]:
        """What each online set reports as its maximum (W); 2400 when it reports nothing. A set
        that reports 0 counts as 0 (blocked by someone else), not as the default."""
        out = []
        for v in views:
            if v.report is None or not v.online:
                continue
            value = v.report.charge_max_limit if kind == "charge" else v.report.inverse_max_power
            out.append(2400 if value is None else int(value))
        return out

    def auto_power_parts(self) -> dict[str, list[int]]:
        """The automatic total maximum per direction, as its parts (one per online set)."""
        views = self._views()
        return {"charge": self._reported(views, "charge"), "deliver": self._reported(views, "deliver")}

    def _charge_kw(self, views: list[SetView]) -> float:
        limits = self._reported(views, "charge")
        settings_max = self.engine.settings.max_charge_power
        total = float(sum(limits))
        if settings_max is not None:
            total = min(total, float(settings_max))
        return total / 1000

    def _deliver_kw(self, views: list[SetView]) -> float:
        limits = self._reported(views, "deliver")
        settings_max = self.engine.settings.max_deliver_power
        total = float(sum(limits))
        if settings_max is not None:
            total = min(total, float(settings_max))
        return total / 1000

    def power_limits_kw(self) -> tuple[float, float]:
        """(charge, deliver) kW of the online sets within the settings, for the planner."""
        views = self._views()
        charge, deliver = self._charge_kw(views), self._deliver_kw(views)
        s = self.engine.settings
        online = [v for v in views if v.report is not None and v.online]
        if len(online) > 1:
            # The sets' circuits, both directions, as the engine limits them (OPDRACHT-groepszekering-per-fase):
            # per circuit (by phase when nothing is filled in) within its fuse.
            groups = fuse_groups(online, s.group_fuse, s.fuse_margin)
            if groups:
                charges = dict(zip((v.key for v in online), self._reported(online, "charge"), strict=True))
                delivers = dict(zip((v.key for v in online), self._reported(online, "deliver"), strict=True))
                charge = min(charge, sum(within_groups(charges, groups).values()) / 1000)
                deliver = min(deliver, sum(within_groups(delivers, groups).values()) / 1000)
        elif s.group_fuse is not None:
            group = s.group_fuse * NOMINAL_V * s.fuse_margin / 100 / 1000  # one set: only a filled-in group fuse
            charge, deliver = min(charge, group), min(deliver, group)
        return charge, deliver

    # --- checks while live: a second controller, smartMode (PLAN-M4b §2.2, §2.7) ---------

    SETTLE_FOR_CHECK = 6.0
    NOT_APPLIED_AFTER = 20.0
    EARLIER_COMMAND_FOR = 30.0
    """A report equal to a command ZEPHYR sent this recently is a set catching up, not foreign."""
    """A set that still reports its old limits is starting, not controlled by someone else, until
    this long after the write (start from 0 W with the relay open: 9-17 s, seen 25-11)."""
    FOREIGN_WINDOW = 300.0
    RESTART_GRACE = 180.0
    """OPDRACHT-set-hangt-tekort-en-herstart §2.4: after the set comes back online or restarts it
    may repeat its last limit from before (6-12: 640 W after 7 min off). In this time a different
    limit is not a second controller; ZEPHYR writes its own once and checks normally after that."""

    RESTART_GAP = 60.0
    """A set back after this long without a new report (and an offline episode) restarted or reconnected."""
    RESTART_TS_BACK = 60
    """A report whose own ``timestamp`` is this much older than the previous one: the set restarted."""
    RESTART_MESSAGE_ID_BACK = 1000
    """``messageId`` this much lower. The sets seen so far count 0–255 and wrap every few minutes
    (40 diagnostics 25-11 – 7-12): a drop there is no restart. Before, every drop counted, and
    ``restart_rewrite`` came 136 times in 18 h (6/7-12)."""

    def _restart_at(self, key: str, report: Any, now: float) -> float | None:
        """When the set last restarted or came back (OPDRACHT-restart-rewrite-en-historie §2.1)."""
        seen = self._report_seen.get(key)
        if seen is None or report.timestamp != seen[1]:
            if seen is not None:
                reason, details = None, {}
                episodes = self.runtime.coordinators[key].health.episodes
                back = episodes[-1][1] if episodes else None
                if back is not None and back >= seen[0] and now - seen[0] >= self.RESTART_GAP:
                    reason, details = "offline", {"gap_s": round(now - seen[0])}
                elif report.timestamp is not None and seen[1] is not None and report.timestamp < seen[1] - self.RESTART_TS_BACK:
                    reason, details = "ts_back", {"ts_before": seen[1], "ts_after": report.timestamp}
                previous_id = self._message_ids.get(key)
                if (
                    reason is None
                    and report.message_id is not None
                    and previous_id is not None
                    and previous_id[0] - report.message_id > self.RESTART_MESSAGE_ID_BACK
                ):
                    reason, details = "message_id_back", {"id_before": previous_id[0], "id_after": report.message_id}
                if reason is not None:
                    self._set_restart[key] = (now, reason, details)
            self._report_seen[key] = (now, report.timestamp)
        if report.message_id is not None:
            self._message_ids[key] = (report.message_id, report.timestamp)
        restart = self._set_restart.get(key)
        return None if restart is None else restart[0]

    def restart_rewrites_24h(self, key: str, now: float | None = None) -> int:
        now = time.monotonic() if now is None else now
        return sum(1 for t in self._restart_rewrites.get(key, ()) if now - t <= 86400)

    def _check_reports(self, now: float) -> None:
        for key, writer in self.writers.items():
            data = self.runtime.coordinators[key].data
            report = data.report if data and data.online else None
            if report is None or writer.last_props is None or writer.last_at is None:
                continue
            if self._checked_report.get(key) == report.timestamp:
                continue
            settling = now - writer.last_at < self.SETTLE_FOR_CHECK
            # The limits are checked against the last command that set them, not the last write:
            # after SOC limits or gridReverse another system could otherwise drive unseen (scan #3).
            sent = writer.last_limits or {}
            limits_at = writer.limits_at if writer.limits_at is not None else writer.last_at
            if report.calibrating or report.bypass or report.fault:
                # The set itself changes its limits (own calibration, bypass, a fault): not a second
                # controller. ZEPHYR leaves such a set alone and checks again afterwards.
                self._checked_report[key] = report.timestamp
                continue
            limits_sent = "inputLimit" in sent and "outputLimit" in sent
            mismatch = limits_sent and (
                abs(report.input_limit - sent["inputLimit"]) > 20 or abs(report.output_limit - sent["outputLimit"]) > 20
            )
            restart = self._restart_at(key, report, now)
            # §2.1.2: a report equal to one of ZEPHYR's own commands of the last 30 s is a set
            # catching up, never a restart to rewrite (that check runs again below).
            catching_up = mismatch and _matches_earlier(
                report.input_limit, report.output_limit, writer.recent, now, self.EARLIER_COMMAND_FOR
            )
            if (
                mismatch
                and not catching_up
                and restart is not None
                and now - restart < self.RESTART_GRACE
                and self._restart_rewritten.get(key) != restart
            ):
                # §2.4: a set just back from offline or a restart repeats its old limit. Write ZEPHYR's
                # own once; only a difference that comes back after that counts.
                self._restart_rewritten[key] = restart
                self._checked_report[key] = report.timestamp
                writer.send(dict(sent))
                self._restart_rewrites.setdefault(key, deque(maxlen=200)).append(now)
                _, why, details = self._set_restart[key]
                self._log_event(
                    "restart_rewrite",
                    set=self.runtime.coordinators[key].number,
                    reported=[report.input_limit, report.output_limit],
                    sent=[sent["inputLimit"], sent["outputLimit"]],
                    after_s=round(now - restart, 1),
                    why=why,
                    **details,
                )
                continue
            # Scan #4: acMode as a second signal. In the tester's diagnostics (1–3-12) the set changed
            # acMode only within a minute of ZEPHYR's own command, never by itself. Only while the
            # set runs, and not while ZEPHYR's own acMode may still be on its way.
            ac_mismatch = (
                not mismatch
                and writer.last_ac_mode is not None
                and report.ac_mode is not None
                and report.ac_mode != writer.last_ac_mode
                and abs(report.ac_exchange) >= FAILED_START_W
                and (writer.ac_mode_at is None or now - writer.ac_mode_at >= self.NOT_APPLIED_AFTER)
                and not settling
            )
            before = writer.limits_before
            still_old = before is not None and abs(report.input_limit - before[0]) <= 20 and abs(report.output_limit - before[1]) <= 20
            earlier = catching_up
            if settling and not (mismatch and not still_old and not earlier):
                # Right after an own write the set may still be applying it. Only a value ZEPHYR
                # did not send (not the new one, not the one before, none of its recent ones) is
                # checked at once: in a fight ZEPHYR rewrites the set every few seconds and the
                # check would otherwise wait forever (3-12, set 2 test).
                continue
            if mismatch and still_old and now - limits_at < self.NOT_APPLIED_AFTER:
                continue  # the set has not applied the command yet (starting): check the next report
            if mismatch and still_old and abs(report.ac_exchange) < FAILED_START_W and self.engine.distributor.blocked(key, now):
                # M7c §8: a failed start (a cold battery in the garage that does not start): the
                # distributor blocked the set and moved on. Not a second controller.
                self._checked_report[key] = report.timestamp
                continue
            if earlier:
                # 28-11: ZEPHYR sent A and soon B; the set still shows A. That is ZEPHYR's own
                # command, a set catching up, not a second controller: check the next report.
                continue
            self._checked_report[key] = report.timestamp
            reverted = writer.last_props.get("smartMode") == 1 and report.smart_mode == 0
            if reverted and not self._reverted.get(key):
                writer.stats.smartmode_reverted.append(now)
            self._reverted[key] = reverted
            self._smartmode_issue(key, now)
            if ac_mismatch:
                self._foreign.append(now)
                context = {**self._foreign_context(key, report, sent, now), "ac_mode_sent": writer.last_ac_mode}
                self._log_event("foreign_report", **context)
                LOGGER.warning(
                    "Set %s reports acMode %s; ZEPHYR's last was %s",
                    self.runtime.coordinators[key].number,
                    report.ac_mode,
                    writer.last_ac_mode,
                )
            if mismatch:
                self._foreign.append(now)
                self._foreign_seen.append(
                    {
                        "set": self.runtime.coordinators[key].number,
                        "reported": [report.input_limit, report.output_limit],
                        "sent": [sent["inputLimit"], sent["outputLimit"]],
                        "after_s": round(now - limits_at, 1),
                    }
                )
                del self._foreign_seen[:-4]
                self._log_event("foreign_report", **self._foreign_context(key, report, sent, now))
                LOGGER.warning(
                    "Set %s reports limits ZEPHYR did not write (in %s / out %s, sent %s / %s)",
                    self.runtime.coordinators[key].number,
                    report.input_limit,
                    report.output_limit,
                    sent["inputLimit"],
                    sent["outputLimit"],
                )
        recent = [t for t in self._foreign if now - t <= self.FOREIGN_WINDOW]
        if len(recent) >= 2:
            self._foreign.clear()
            self.hass.async_create_task(self._stop_for_second_controller())

    FOREIGN_BEFORE_LIVE = 300.0
    """Live waits until no other system changed a set's limits for this long (scan #5)."""
    OWN_WRITE_SETTLES = 60.0
    """A change of limits this soon after ZEPHYR wrote to the set (leaving live, a test) is ZEPHYR's own."""

    def _watch_limits_in_shadow(self, now: float) -> None:
        """In shadow mode ZEPHYR writes nothing: limits that change belong to another system.

        The case of a tester with several sets: Gielz or a proxy still drives the sets when live is switched on. Live
        would only stop after two clashes; now the panel says beforehand why it waits."""
        for key, coordinator in self.runtime.coordinators.items():
            data = coordinator.data
            report = data.report if data is not None and data.online else None
            if report is None:
                continue
            seen = (report.timestamp, report.input_limit, report.output_limit)
            before = self._shadow_limits.get(key)
            self._shadow_limits[key] = seen
            if before is None or before[0] == seen[0]:
                continue
            if abs(seen[1] - before[1]) <= 20 and abs(seen[2] - before[2]) <= 20:
                continue
            if report.calibrating or report.bypass or report.fault:
                continue  # the set changes its own limits
            writer = self.writers.get(key)
            if writer is not None and writer.last_at is not None and now - writer.last_at < self.OWN_WRITE_SETTLES:
                continue
            if now - self.foreign_in_shadow.get(key, -1e9) > self.FOREIGN_BEFORE_LIVE:
                self._log_event(
                    "foreign_in_shadow",
                    set=coordinator.number,
                    reported=[seen[1], seen[2]],
                    before=[before[1], before[2]],
                )
            self.foreign_in_shadow[key] = now
            d_in, d_out = seen[1] - before[1], seen[2] - before[2]
            output = abs(d_out) >= abs(d_in)
            self.foreign_changes.append(
                ForeignChange(
                    at=now,
                    set=coordinator.display_name,
                    limit="output" if output else "input",
                    from_w=int(before[2] if output else before[1]),
                    to_w=int(seen[2] if output else seen[1]),
                )
            )

    SMARTMODE_ISSUE_AT = 4
    """Fall-backs to smartMode 0 within an hour from which the user gets a repair (scan #4)."""

    def _smartmode_issue(self, key: str, now: float) -> None:
        """Repair while a set falls back from ZEPHYR's RAM control more than 3 times an hour."""
        stats = self.writers[key].stats
        count = sum(1 for t in stats.smartmode_reverted if now - t <= HOUR)
        issue_id = f"smartmode_reverted_{key}"
        if count >= self.SMARTMODE_ISSUE_AT:
            number = self.runtime.coordinators[key].number
            if self._smartmode_issues.get(issue_id) == count:
                return
            if issue_id not in self._smartmode_issues:
                LOGGER.warning("Set %s fell back to smartMode 0 %s times in the last hour", number, count)
                self._log_event("smartmode_reverted", set=number, count=count)
            self._smartmode_issues[issue_id] = count
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="smartmode_reverted",
                translation_placeholders={"number": str(number), "count": str(count)},
            )
        elif count == 0 and issue_id in self._smartmode_issues:
            del self._smartmode_issues[issue_id]
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _foreign_context(self, key: str, report: Any, sent: Mapping[str, int], now: float) -> dict[str, Any]:
        """All a later look needs to tell a real second controller from a false alarm."""
        writer = self.writers[key]
        age = None
        if report.timestamp:
            age = round(dt_util.utcnow().timestamp() - report.timestamp, 1)
        return {
            "set": self.runtime.coordinators[key].number,
            "reported": [report.input_limit, report.output_limit],
            "sent": [sent.get("inputLimit"), sent.get("outputLimit")],
            "after_s": round(now - (writer.limits_at or writer.last_at or now), 1),
            "last_write": sorted(writer.last_props) if writer.last_props else None,
            "before": list(writer.limits_before) if writer.limits_before else None,
            "recent": [[round(now - at, 1), lim_in, lim_out] for at, lim_in, lim_out in writer.recent],
            "report_age_s": age,
            "smart_mode": [sent.get("smartMode"), report.smart_mode],
            "ac_mode": None if report.ac_mode is None else int(report.ac_mode),
            "ac_status": report.ac_status,
            "pack_state": None if report.pack_state is None else int(report.pack_state),
            "soc": report.soc,
            "power": round(report.ac_exchange),
            "foreign_in_window": len([t for t in self._foreign if now - t <= self.FOREIGN_WINDOW]),
        }

    async def _stop_for_second_controller(self) -> None:
        """Another system writes to the set: stop writing, back to shadow, tell the user (L4)."""
        if self.shadow:
            return
        self.shadow = True
        self.wanted_live = False  # the user decides when to take over again (L4)
        self.live_since = None
        self.engine.set_live(False, time.monotonic(), self._views())
        self.note_live("shadow", "second_controller", reports=list(self._foreign_seen))
        self._foreign_seen.clear()
        # Once 0 W, as when switching off by hand: the set must not stay at ZEPHYR's last power.
        await self._all_to_zero()
        self._log_event("second_controller")
        ir.async_create_issue(
            self.hass, DOMAIN, "second_controller", is_fixable=False, severity=ir.IssueSeverity.ERROR, translation_key="second_controller"
        )
        LOGGER.error("Another system controls the set: ZEPHYR stopped writing and is back in shadow mode")
        self.async_step()

    def _apply_poll_interval(self) -> None:
        active = self.engine.mode is not Mode.STANDBY
        interval = timedelta(seconds=SCAN_INTERVAL_ACTIVE if active else SCAN_INTERVAL_IDLE)
        for coordinator in self.runtime.coordinators.values():
            coordinator.update_interval = interval


def _matches_earlier(lim_in: int, lim_out: int, recent: Iterable[tuple[float, int, int]], now: float, within: float) -> bool:
    """True when (in, out) equals, within 20 W, a command sent in the last ``within`` seconds."""
    return any(now - at <= within and abs(lim_in - a) <= 20 and abs(lim_out - b) <= 20 for at, a, b in recent)


def _limits(options: Mapping[str, Any]) -> dict[str, Any]:
    defaults = Settings()
    return {
        CONF_MAX_CHARGE_POWER: _total(options.get(CONF_MAX_CHARGE_POWER)),
        CONF_MAX_DELIVER_POWER: _total(options.get(CONF_MAX_DELIVER_POWER)),
        **_solar(options),
        CONF_MAIN_FUSE: main_fuse(options),
        CONF_FUSE_MARGIN: float(options.get(CONF_FUSE_MARGIN, defaults.fuse_margin)),
        CONF_MAX_GRID_IMPORT: _total(options.get(CONF_MAX_GRID_IMPORT)),
        CONF_GROUP_FUSE: _amps(options.get(CONF_GROUP_FUSE)),
        CONF_MIN_SOC: float(options.get(CONF_MIN_SOC, defaults.min_soc)),
        CONF_MAX_SOC: float(options.get(CONF_MAX_SOC, defaults.max_soc)),
        CONF_TARGET_GRID_DELIVER: float(options.get(CONF_TARGET_GRID_DELIVER, defaults.target_grid_deliver)),
        CONF_TARGET_GRID_CHARGE: float(options.get(CONF_TARGET_GRID_CHARGE, defaults.target_grid_charge)),
    }


def _distributor_options(options: Mapping[str, Any]) -> dict[str, Any]:
    """The distributor's options (OPDRACHT-verdeler-opties, -voorkeursset); live, like the limits."""
    preferred = str(options.get(CONF_PREFERRED_SET) or "")
    return {
        CONF_SWAP_KWH: float(options.get(CONF_SWAP_KWH, Settings().swap_kwh)),
        CONF_ALL_SETS_ACTIVE: bool(options.get(CONF_ALL_SETS_ACTIVE, False)),
        CONF_EQUAL_POWER: bool(options.get(CONF_EQUAL_POWER, False)),
        CONF_PREFERRED_SET: int(preferred) if preferred.isdigit() and int(preferred) > 0 else None,
    }


def _solar(options: Mapping[str, Any]) -> dict[str, Any]:
    """The thresholds of charging from solar (OPDRACHT-zonneladen-instelbaar); minimum on-time in minutes."""
    defaults = Settings()
    out: dict[str, Any] = {
        CONF_SOLAR_START_POWER: int(float(options.get(CONF_SOLAR_START_POWER, defaults.solar_start_power))),
        CONF_SOLAR_START_WINDOW: float(options.get(CONF_SOLAR_START_WINDOW, defaults.solar_start_window)),
        CONF_SOLAR_STOP_DELAY: float(options.get(CONF_SOLAR_STOP_DELAY, defaults.solar_stop_delay)),
    }
    minutes = options.get(CONF_SOLAR_MIN_ON)
    out[CONF_SOLAR_MIN_ON] = defaults.solar_min_on if minutes is None else float(minutes) * 60
    return out


def main_fuse(options: Mapping[str, Any]) -> float:
    """The main fuse in A per phase: as filled in, else by the connection (1 × 35 A, 3 × 25 A)."""
    value = _amps(options.get(CONF_MAIN_FUSE))
    if value is not None:
        return value
    return 25.0 if options.get(CONF_GRID_PHASES, GRID_PHASES_ONE) == GRID_PHASES_THREE else 35.0


def _kw(value: Any) -> float | None:
    try:
        kw = float(value)
    except (TypeError, ValueError):
        return None
    return kw if kw > 0 else None


def peak_shaving_active(hass: HomeAssistant, options: Mapping[str, Any], table: Any) -> bool:
    """OPDRACHT-capaciteitstarief: on, and the tariffs are Belgian in Flanders (the region, else the
    grid area's region; neither chosen counts as Flanders). Wallonia and Brussels have no capacity tariff."""
    return bool(options.get(CONF_PEAK_SHAVING)) and peak_shaving_possible(hass, options, table)


def peak_shaving_possible(hass: HomeAssistant, options: Mapping[str, Any], table: Any) -> bool:
    """The tariffs are Belgian in Flanders: the switch can be turned on (OPDRACHT-capaciteitstarief)."""
    from .websocket_api import tariff_country

    if tariff_country(hass, options, table) != "BE":
        return False
    region = options.get(CONF_TARIFF_REGION) or None
    area = options.get(CONF_TARIFF_GRID_AREA)
    if region is None and area and table is not None:
        region = table.grid_area_region(area)
    return region in (None, "VL")


def _amps(value: Any) -> float | None:
    try:
        amps = float(value)
    except (TypeError, ValueError):
        return None
    return amps if amps > 0 else None


def _total(value: Any) -> int | None:
    """A total maximum from the options: None (empty) or 0 = automatic."""
    try:
        watts = int(float(value))
    except (TypeError, ValueError):
        return None
    return watts if watts > 0 else None


PEAK_TARIFF_DEFAULT: Final = 56.0
"""€/kW/year excl. VAT without a chosen grid area: about the Flemish average (VREG 2025)."""
PEAK_VAT: Final = 0.06
"""Belgian VAT on electricity for households, also on the capacity tariff (P5b)."""
PEAK_RESERVE_PER_SET: Final = 2.0
"""kWh per set kept for peaks by default (backtest on Fluvius open data, §11)."""

TWIN_VALUE_ETA: Final = 0.9
"""Efficiency to value the battery content with until the sets have a measured one."""


LIVE_SETTING_KEYS: Final = (CONF_MIN_SOC, CONF_MAX_SOC, CONF_TARGET_GRID_DELIVER, CONF_TARGET_GRID_CHARGE)


def settings_from_options(options: Mapping[str, Any]) -> Settings:
    """Settings with the values the user chose in the options."""
    changes: dict[str, Any] = {key: float(options[key]) for key in LIVE_SETTING_KEYS if key in options}
    for key in (CONF_MAX_CHARGE_POWER, CONF_MAX_DELIVER_POWER):
        changes[key] = _total(options.get(key))
    changes.update(_solar(options))
    changes.update(_distributor_options(options))
    changes.update(
        {k: v for k, v in _limits(options).items() if k in (CONF_MAIN_FUSE, CONF_FUSE_MARGIN, CONF_MAX_GRID_IMPORT, CONF_GROUP_FUSE)}
    )
    return Settings().with_changes(**changes)


def _measured_nothing(result: Mapping[str, Any]) -> bool:
    """A set's own-use result in which every figure is 0 or missing."""
    keys = ("standby_w", "awake_w", "standby_packs_w", "awake_packs_w")
    return all(result.get(k) in (None, 0, 0.0) for k in keys)
