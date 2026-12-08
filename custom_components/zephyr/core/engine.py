"""ZephyrEngine: one step = modes → safety → controller → per-set targets → write rules.

Pure and deterministic: time and measurements come in, commands and state
go out. The Home Assistant layer decides whether the commands are sent
(shadow mode: never).

Modes Standby, Zero meter, Fast charge, Fast discharge and Dynamic Forecasting
(the planner's action per quarter, SPEC-planner §7). With more than one set the
distributor (``core/distributor.py``, M7b) shares the setpoint, in shadow mode only:
each twin follows its own setpoint. Live with more than one set, the whole setpoint still
goes to the first available set until M7c.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Any, Final

from .controller import ControllerInput, ZeroMeterController
from .counters import SetCounters
from .device_table import charging_allowed_by_temperature, cold_startup_time, delivering_allowed_by_temperature, startup_time
from .distributor import FAST, NORMAL, PLANNED, Distributor, DistSet
from .excluded_load import ExclusionAligner, exclusion_for_controller
from .grid_filter import GridFilter
from .grid_guard import NOMINAL_V, PHASES, GridGuard, PhaseReading
from .models import AcMode, GridReverse, SetReport
from .p1_profile import P1Profile
from .peak import PeakShaver
from .planner import Action as PlanAction
from .pulsing import PulseDetector
from .settings import Settings
from .twin import GridTally, TwinSet
from .zensdk import grid_reverse_command, power_command, soc_limits_command, standby_command


class Mode(StrEnum):
    STANDBY = "standby"
    ZERO_METER = "zero_meter"
    FAST_CHARGE = "fast_charge"
    FAST_DISCHARGE = "fast_discharge"
    FORECAST = "dynamic_forecasting"


MODE_ORDER = (Mode.STANDBY, Mode.FORECAST, Mode.FAST_CHARGE, Mode.FAST_DISCHARGE, Mode.ZERO_METER)
"""Order of the modes in the mode list (select and panel; 02-12)."""


def mode_options(has_planner: bool) -> list[Mode]:
    """The modes to choose from in :data:`MODE_ORDER`; Dynamic Forecasting only with a planner."""
    return [m for m in MODE_ORDER if has_planner or m is not Mode.FORECAST]


ZERO_METER_MODES = (Mode.ZERO_METER, Mode.FORECAST)
"""Modes that follow the P1 meter."""
PLAN_RESTART_PAUSE = 120.0
BATTERY_HISTORY_FOR = 60.0
"""s of real battery power kept for the virtual P1 at the moment of a measurement (§7.2)."""
"""s: grid charging (L) and export (X) start only after grid charging was off this long (§7)."""
PLAN_CHARGE_GRACE = 10.0
"""s: grid charging stops when the plan has not said L for this long (§7)."""


class Action(StrEnum):
    STANDBY = "standby"
    CHARGE = "charge"
    DELIVER = "deliver"
    HOLD = "hold"
    BLOCKED = "blocked"
    CALIBRATION = "calibration"


TWIN_ADOPT_W: Final = 50.0
"""A real set running at least this much: a fresh twin starts at its power."""
KEEP_AWAKE_WINDOW: Final = 60.0
"""The house load of this last minute decides whether the battery may stay awake."""
KEEP_AWAKE_MARGIN: Final = 50.0
KEEP_AWAKE_AFTER: Final = 600.0
"""Only within 10 minutes after the battery last delivered."""


class ReasonCode(StrEnum):
    STANDBY_MODE = "standby_mode"
    P1_MISSING = "p1_missing"
    P1_LOST = "p1_lost"
    P1_STALE = "p1_stale"
    P1_PROBE = "p1_probe"
    P1_HOLD_FIXED = "p1_hold_fixed"
    P1_TOO_SLOW = "p1_too_slow"
    NO_SET = "no_set"
    DELIVERING = "delivering"
    CHARGING_SOLAR = "charging_solar"
    IDLE_SMALL = "idle_small"
    CHARGING_SOLAR_SKIPPED = "charging_solar_skipped"
    FULL = "full"
    EMPTY = "empty"
    BLOCKED = "blocked"
    SWITCHING = "switching"
    FAST_CHARGE = "fast_charge"
    FAST_DISCHARGE = "fast_discharge"
    RECHARGE_MIN = "recharge_min"
    TEMPERATURE = "temperature"
    CALIBRATING = "calibrating"
    NOT_EXPENSIVE = "not_expensive"
    """No longer given (0.8.152); kept for old logs."""
    NO_PRICES = "no_prices"
    """No longer given (0.8.152); kept for old logs."""
    RESERVE_CHARGE = "reserve_charge"
    """No longer given (0.8.152); kept for old logs."""
    PLAN_CHARGE = "plan_charge"
    PLAN_CHARGE_WAIT = "plan_charge_wait"
    PLAN_HOLD = "plan_hold"
    PLAN_HOLD_EXPORT = "plan_hold_export"
    PLAN_EXPORT = "plan_export"
    PULSING_LOAD = "pulsing_load"
    KEEP_AWAKE = "keep_awake"
    PEAK_SHAVING = "peak_shaving"
    PEAK_EXCEEDED = "peak_exceeded"


DELIBERATE_CHARGE = frozenset({ReasonCode.FAST_CHARGE, ReasonCode.RECHARGE_MIN, ReasonCode.RESERVE_CHARGE, ReasonCode.PLAN_CHARGE})
"""Reasons for charging from the grid on purpose (not counted as the battery working against the meter)."""


REASON_TEXT: dict[ReasonCode, tuple[str, str]] = {
    ReasonCode.STANDBY_MODE: ("Standby mode.", "Modus Standby."),
    ReasonCode.P1_MISSING: (
        "No P1 reading yet: choose the P1 meter in the ZEPHYR options.",
        "Nog geen P1-meting: kies de P1-meter bij de opties van ZEPHYR.",
    ),
    ReasonCode.P1_LOST: ("No P1 reading for {age} s: sets in standby.", "Geen P1-meting sinds {age} s: sets in standby."),
    ReasonCode.P1_STALE: ("No fresh P1 reading ({age} s): battery at 0 W.", "Geen verse P1-meting ({age} s): accu op 0 W."),
    ReasonCode.P1_PROBE: (
        "P1 silent in balance ({age} s): a step of {step} W to see if the meter answers.",
        "P1 stil in balans ({age} s): een stap van {step} W om te zien of de meter reageert.",
    ),
    ReasonCode.P1_HOLD_FIXED: (
        "P1 silent at a fixed power ({age} s): the set keeps {power} W.",
        "P1 stil bij een vast vermogen ({age} s): de set houdt {power} W aan.",
    ),
    ReasonCode.P1_TOO_SLOW: (
        "The P1 meter reports too slowly ({interval} s); zero-meter control is paused.",
        "De P1-meter meldt te traag ({interval} s); Nul op de meter staat stil.",
    ),
    ReasonCode.NO_SET: ("No set available.", "Geen set beschikbaar."),
    ReasonCode.DELIVERING: ("Delivering {power} W to the house (grid {grid} W).", "Levert {power} W aan het huis (net {grid} W)."),
    ReasonCode.CHARGING_SOLAR: ("Charging {power} W from solar surplus.", "Laadt {power} W uit zonne-overschot."),
    ReasonCode.IDLE_SMALL: ("Demand too small ({power} W): battery idle.", "Vraag te klein ({power} W): accu staat stil."),
    ReasonCode.CHARGING_SOLAR_SKIPPED: (
        "Not charging from the solar surplus ({surplus} W): too small or not yet lasting.",
        "Laadt niet uit het zonne-overschot ({surplus} W): te klein of nog niet lang genoeg.",
    ),
    ReasonCode.FULL: ("Battery full ({soc} %): charging stopped.", "Accu vol ({soc} %): laden gestopt."),
    ReasonCode.EMPTY: ("Battery empty ({soc} %): delivering stopped.", "Accu leeg ({soc} %): leveren gestopt."),
    ReasonCode.BLOCKED: ("Delivering is blocked.", "Leveren is geblokkeerd."),
    ReasonCode.SWITCHING: (
        "Waiting before switching between charging and delivering.",
        "Wacht even voor de wissel tussen laden en leveren.",
    ),
    ReasonCode.FAST_CHARGE: ("Fast charging to {soc} %.", "Snel opladen tot {soc} %."),
    ReasonCode.FAST_DISCHARGE: ("Fast discharging to {soc} %.", "Snel ontladen tot {soc} %."),
    ReasonCode.RECHARGE_MIN: ("Below the minimum SOC: recharging with {power} W.", "Onder het minimum: bijladen met {power} W."),
    ReasonCode.TEMPERATURE: ("Temperature outside the safe range ({temp} °C).", "Temperatuur buiten het veilige bereik ({temp} °C)."),
    ReasonCode.CALIBRATING: ("The set is calibrating itself.", "De set kalibreert zichzelf."),
    ReasonCode.NOT_EXPENSIVE: (
        "Delivering only in the most expensive hours (next from {next}).",
        "Levert alleen in de duurste uren (volgende vanaf {next}).",
    ),
    ReasonCode.NO_PRICES: ("No prices: delivering paused.", "Geen prijzen: leveren staat stil."),
    ReasonCode.RESERVE_CHARGE: (
        "Charging {power} W from the grid to the reserve of {reserve} % (cheap hour).",
        "Laadt {power} W uit het net tot de reserve van {reserve} % (goedkoop uur).",
    ),
    ReasonCode.PLAN_CHARGE: ("Plan: charging {power} W from the grid.", "Plan: laadt {power} W uit het net."),
    ReasonCode.PLAN_CHARGE_WAIT: (
        "Plan: grid charging starts after a pause of 2 minutes.",
        "Plan: laden uit het net start na een pauze van 2 minuten.",
    ),
    ReasonCode.PLAN_HOLD: ("Plan: holding, the battery does not deliver now.", "Plan: vasthouden, de accu levert nu niet."),
    ReasonCode.PLAN_HOLD_EXPORT: (
        "Plan: holding, the solar surplus goes to the grid (exporting it now pays more than storing it).",
        "Plan: vasthouden, het zon-overschot gaat naar het net (nu terugleveren levert meer op dan opslaan).",
    ),
    ReasonCode.PLAN_EXPORT: ("Plan: exporting {power} W from the battery.", "Plan: levert {power} W terug uit de accu."),
    ReasonCode.KEEP_AWAKE: (
        "Demand dipped: the battery stays awake at {power} W (the house uses at least {house} W).",
        "Vraag even weg: de accu blijft wakker op {power} W (het huis gebruikt minstens {house} W).",
    ),
    ReasonCode.PEAK_SHAVING: (
        "Quarter peak: the battery at {power} W keeps this quarter under {target} kW.",
        "Kwartierpiek: de accu op {power} W houdt dit kwartier onder {target} kW.",
    ),
    ReasonCode.PEAK_EXCEEDED: (
        "Quarter peak above {target} kW: the battery delivers {power} W to keep the new peak low.",
        "Kwartierpiek boven {target} kW: de accu levert {power} W om de nieuwe piek laag te houden.",
    ),
    ReasonCode.PULSING_LOAD: (
        "Pulsing load (every {period} s, {low}-{high} W): the battery holds the base load, {power} W.",
        "Pulserende belasting (elke {period} s, {low}-{high} W): de accu houdt de basislast aan, {power} W.",
    ),
}


@dataclass(frozen=True, slots=True)
class Reason:
    code: ReasonCode
    params: dict[str, Any] = field(default_factory=dict)

    def text(self, language: str = "en") -> str:
        en, nl = REASON_TEXT[self.code]
        template = nl if language.startswith("nl") else en
        return template.format(**self.params)


@dataclass(frozen=True, slots=True)
class SetView:
    """What the engine needs from one set."""

    key: str
    number: int
    report: SetReport | None
    online: bool
    enabled: bool = True
    capacity_kwh: float = 0.0
    """Usable capacity (kWh); the twin keeps its own SOC with it (0: the real SOC)."""
    phase: str | None = None
    """``L1``/``L2``/``L3`` as the user set it; None: unknown (OPDRACHT-sets-naam-fase §2)."""
    own_max_charge: int | None = None
    own_max_deliver: int | None = None
    """Own maximum of this set (W), the user's setting; None = the device's (OPDRACHT-verdeler-opties §1)."""
    own_min_soc: float | None = None
    """Own minimum SOC (%, B24), above the general one: the set counts as empty there."""
    eta_charge: float | None = None
    eta_deliver: float | None = None
    """Measured efficiency (T4 counters, DC/AC charging, AC/DC delivering); None until learned."""
    calibrating: bool = False
    """The set calibrates itself (``socStatus`` 1, at most ``SET_CALIBRATION_MAX``): it does not
    deliver until it is done; charging stays allowed."""
    fuse_group: str | None = None
    """OPDRACHT-groepszekering-per-fase §2: the circuit (group) the user put this set on; None: by phase."""
    cap: tuple[int, float] | None = None
    """OPDRACHT-set-vermogen-temperatuur: during a shortfall (+1 charging, −1 delivering) the W
    the set can do now; the controller and the distributor do not ask more."""


@dataclass(frozen=True, slots=True)
class Command:
    key: str
    props: dict[str, int]
    kind: str
    """"power", "standby", "soc_limits" or "grid_reverse" (``gridReverse`` may also ride along
    with another command for the same set)."""
    cause: str | None = None
    """For the counters, when it differs from ``kind``: "startup" for SOC limits when the set is first seen."""

    @property
    def kinds(self) -> list[str]:
        """What to count for this command: its cause, and ``grid_reverse`` when it rides along."""
        first = self.cause or self.kind
        if self.kind != "grid_reverse" and "gridReverse" in self.props:
            return [first, "grid_reverse"]
        return [first]


@dataclass(frozen=True, slots=True)
class StepResult:
    mode: Mode
    action: Action
    reason: Reason
    setpoint: int
    """Total setpoint in W (+ charging)."""
    targets: dict[str, int]
    commands: tuple[Command, ...]
    grid_power: float | None
    p1_ok: bool
    p1_interval: float | None
    mode_finished: bool
    """Fast charge/discharge reached its goal; the caller returns to the previous mode."""
    battery_power: float | None = None
    """Battery power the engine worked with (the twin's in shadow mode)."""
    measured_grid_power: float | None = None
    """P1 as measured; differs from ``grid_power`` only in shadow mode with the twin."""


@dataclass(slots=True)
class _SetState:
    last_power: int | None = None
    last_sent_at: float = -1e9
    last_ac_mode: AcMode | None = None
    standby: bool = False
    zero_since: float | None = None
    full: bool = False
    empty: bool = False
    limits_checked: bool = False
    seen: bool = False
    """SOC limits checked once since the start: a later check is a settings change, not ``startup``."""
    flash_paused: bool = False
    grid_reverse_sent: tuple[GridReverse, float] | None = None
    grid_reverse_tries: int = 0
    """Writes of ``gridReverse`` the set did not take (MEET-report v2.1.0): after
    ``GRID_REVERSE_TRIES`` ZEPHYR waits ``GRID_REVERSE_PAUSE`` before it tries again."""
    grid_reverse_paused_until: float = 0.0
    relay_state: int | None = None
    """Sign of the last own command: 1 charging, -1 delivering, 0 idle or standby (relay count)."""
    adopt: bool = False
    """Going live: take the set's reported state over at its first report (OPDRACHT-herstart-standby §1)."""
    counters: SetCounters = field(default_factory=SetCounters)


PROBE_FOLLOW_W = 50
FIXED_GRID_MARGIN_W = 500
"""§2.6: hold a fixed setpoint on a silent P1 only with this much room below the grid limit."""
"""W: the sets do about their setpoint (a condition for a P1 probe)."""
PROBES_FOR_NOTICE = 5
"""Probes the meter answered in 24 h before the diagnostics say it reports a change only."""
DEFAULT_GROUP_FUSE = 16.0
"""OPDRACHT-groepszekering-per-fase: a circuit is at least 16 A (3,680 W) unless the user says otherwise."""


@dataclass(frozen=True, slots=True)
class FuseGroup:
    """Sets on one circuit and the W they may do together (both directions)."""

    name: str
    """``group:A`` (the user's), ``phase:L1``, ``phase:?`` (unknown phase) or ``all`` (``group_fuse``)."""
    keys: tuple[str, ...]
    fuse_a: float
    cap_w: float
    default: bool
    """True: 16 A because nothing was filled in."""

    def view(self, numbers: Mapping[str, int]) -> dict[str, Any]:
        return {
            "name": self.name,
            "sets": sorted(numbers[k] for k in self.keys if k in numbers),
            "fuse_a": self.fuse_a,
            "cap_w": round(self.cap_w),
            "default": self.default,
        }


def fuse_groups(views: Sequence[SetView], group_fuse: float | None, margin: float) -> list[FuseGroup]:
    """The circuits the sets share (OPDRACHT-groepszekering-per-fase).

    - Sets the user put in a group (``fuse_group``) share that group;
    - otherwise sets on the same phase share one (sets on different phases never share a
      circuit), and the sets with an unknown phase together, as before;
    - ``group_fuse`` filled in and no groups per set: all sets on one circuit (as before);
      with groups per set it is the fuse of each group.

    Without ``group_fuse`` a circuit is 16 A, and only a circuit with more than one set is
    limited (one set alone stays below it)."""
    if not views:
        return []
    fuse = group_fuse if group_fuse is not None else DEFAULT_GROUP_FUSE
    cap = fuse * NOMINAL_V * margin / 100
    default = group_fuse is None
    if group_fuse is not None and not any(v.fuse_group for v in views):
        return [FuseGroup("all", tuple(v.key for v in views), fuse, cap, False)]
    buckets: dict[str, list[str]] = {}
    for v in views:
        buckets.setdefault(_circuit(v), []).append(v.key)
    return [FuseGroup(name, tuple(keys), fuse, cap, default) for name, keys in buckets.items() if len(keys) > 1 or not default]


def _circuit(v: SetView) -> str:
    if v.fuse_group:
        return f"group:{v.fuse_group}"
    return f"phase:{v.phase}" if v.phase in ("L1", "L2", "L3") else "phase:?"


def within_groups(limits: Mapping[str, float], groups: Sequence[FuseGroup]) -> dict[str, float]:
    """Per set its limit within its circuit: a circuit's cap shared by the members' limits."""
    out = dict(limits)
    for g in groups:
        members = [k for k in g.keys if k in out]
        total = sum(max(0.0, out[k]) for k in members)
        if total > g.cap_w > 0:
            for k in members:
                out[k] = max(0.0, out[k]) * g.cap_w / total
        elif g.cap_w <= 0:
            for k in members:
                out[k] = 0.0
    return out


"""A (M7c §6): the sets' group when *Groep van de sets* is empty and there is more than one set."""
ADOPT_IDLE_W = 50
"""|W| below which a set going live counts as standing still."""


def adopted_state(r: SetReport) -> str:
    """What a set does when ZEPHYR goes live: ``standby`` (smartMode 0, limits 0, no power),
    ``idle`` (limits 0, no power) or ``active``."""
    still = (r.input_limit or 0) == 0 and (r.output_limit or 0) == 0 and abs(r.battery_power_ac) < ADOPT_IDLE_W
    if not still:
        return "active"
    return "standby" if r.smart_mode == 0 else "idle"


GRID_REVERSE_TRIES: Final = 3
GRID_REVERSE_PAUSE: Final = 3600.0


class ZephyrEngine:
    """Decides what every set should do. Keep one instance per installation."""

    def __init__(self, settings: Settings | None = None, mode: Mode = Mode.ZERO_METER) -> None:
        self.settings = (settings or Settings()).validated()
        self.mode = mode
        self.controller = ZeroMeterController(self.settings)
        self.grid_guard = GridGuard(self.settings.main_fuse, self.settings.fuse_margin, self.settings.max_grid_import)
        self.peak = PeakShaver()
        """Quarter peak shaving (OPDRACHT-capaciteitstarief): configured by the HA layer, only in Flanders."""
        self.wall_of: Callable[[float], float | None] = lambda _now: None
        """Wall-clock time (s since the epoch) for the clock quarters (set by the HA layer)."""
        self.grid_filter = GridFilter(self.settings)
        self.pulsing = PulseDetector(self.settings.step_threshold)
        """Pulsing load (OPDRACHT-accu-naar-net §3.3): hold the base load instead of following."""
        self._pulse_seq: int | None = None
        self._pulse_at: float | None = None
        self._house: deque[tuple[float, float]] = deque()
        """House load (P1 − battery) per meter sample, last ``KEEP_AWAKE_WINDOW`` s."""
        self._delivered_at: float | None = None
        self._set_caps: dict[str, float] = {}
        """Per set: W it may charge from the grid now, from the cap of its phase (§7.3)."""
        self._sets: dict[str, _SetState] = {}
        self._p1_value: float | None = None
        self._p1_at: float | None = None
        self._p1_interval: float | None = None
        self._block_since: float | None = None
        self._export_blocked: bool | None = None
        self.grid_reverse_not_taken: dict[str, dict[str, Any]] = {}
        """Per set: the last ``gridReverse`` the set did not take after ``GRID_REVERSE_TRIES`` (diagnostics)."""
        self.peak_kwh = 0.0
        """Energy of short peaks the step filter (B20) left to the grid, since the start (PLANNING 1.3)."""
        self._peak_at: tuple[float, float] | None = None
        self.p1_profile = P1Profile()
        self._stale = False
        self._stale_events: deque[float] = deque(maxlen=10_000)
        self._probe: dict[str, Any] | None = None
        """OPDRACHT-p1-stil-in-balans: the running probe (at, the P1 time it started from, setpoint, result)."""
        self._probe_done_for: float | None = None
        self._fixed: int | None = None
        self.last_probe_fixed = False
        """§2.6: the last resolved probe was at a fixed setpoint (for the log)."""
        """§2.6: the fixed setpoint (W) of plan L or X while it runs, for a silent P1."""
        self._probes: deque[tuple[float, str]] = deque(maxlen=2000)
        """(time, ``alive`` or ``stale``) of the probes, for ``p1_probe_24h``."""
        self.probe_seq = 0
        """Count of probes resolved by this engine (not the restored ones): the log writes each once."""
        self.limits_cause: str | None = None
        """Cause for the next SOC-limit writes when not the first sight (e.g. "calibration")."""
        self.count_commands = True
        """Count commands when they are decided (shadow mode, tests). Live, the writer counts
        them once the set accepted them (``counters_record``)."""
        self.day_of: Callable[[float], str | None] = lambda _now: None
        """Local calendar day for the day totals of the counters (set by the HA layer)."""
        self.last_reason: ReasonCode | None = None
        self.clock: Callable[[], str | None] = lambda: None
        """Wall-clock time (ISO) for the twin's resyncs (set by the HA layer)."""
        self._price_block: Reason | None = None
        self._align_p1 = False
        self._grid_history: deque[tuple[float, float]] = deque(maxlen=100)
        self._started: float | None = None
        self.adopted: dict[str, str] = {}
        """Per set what it did when ZEPHYR went live: standby, idle or active (OPDRACHT-herstart-standby §1.2.4)."""
        self.first_commands: dict[str, str] = {}
        """Per adopted set the kind of its first command after going live; absent: nothing sent yet."""
        self._adopt_new = False
        """Live: a set seen for the first time is taken over at its first report too."""
        self._p1_changed_at: float | None = None
        self._p1_gaps: deque[float] = deque(maxlen=30)
        self._p1_seq = 0
        self._p1_sample_at: float | None = None
        self._p1_measured: float | None = None
        self._twins: dict[str, TwinSet] | None = None
        self.distributor = Distributor()
        self.distributor.swap_kwh = self.settings.swap_kwh
        self.distributor.min_share = (self.settings.min_for(-1), self.settings.min_for(1))
        self.distributor.all_active, self.distributor.equal_power = self.settings.all_sets_active, self.settings.equal_power
        self.distributor.preferred = self.settings.preferred_set
        self._group: list[SetView] | None = None
        self._real_power: dict[str, float] = {}
        self._real_reports: dict[str, SetReport] = {}
        """AC power of each set as it really runs (in shadow mode not the twins')."""
        """Shadow mode with more than one usable set: the sets the distributor shares over (M7b)."""
        self._real_battery: float | None = None
        self._battery_history: deque[tuple[float, float]] = deque()
        """(time, real battery power of the sets), the last BATTERY_HISTORY_FOR s (shadow mode)."""
        self._twin_p1_at: float | None = None
        self._twin_real_at_p1: float | None = None
        self._p1_history: deque[tuple[float, float]] = deque(maxlen=200)
        self.tally_measured = GridTally()
        self._plan: PlanAction | None = None
        self._excluded_load = 0.0
        self.aligner = ExclusionAligner()
        """The excluded load lined up with the P1 (OPDRACHT-niet-uit-accu-sync-met-p1)."""
        self._aligned = 0.0
        self._battery_last = 0.0
        self._stepped = False
        self._excluded_now = 0.0
        """W of the excluded load taken out of the P1 in the last zero-meter step (B41)."""
        self._plan_l_seen = -1e9
        self._grid_charging = False
        self._grid_charge_stopped = -1e9
        self._export_stopped = -1e9
        self._now = 0.0
        self._exporting = False
        self._recharge: dict[str, int] = {}
        """Scan #14: per set below the minimum SOC its recharge power (only those sets charge)."""
        self.tally_virtual = GridTally()
        self._twin_reset()

    def _twin_reset(self) -> None:
        self._real_wh = [0.0, 0.0]
        """Real battery AC energy in shadow mode: charged, delivered (Wh)."""
        self._real_at: float | None = None
        self._twin_day: str | None = None
        self._twin_day_start: dict[str, float] | None = None
        self._twin_last_totals: dict[str, float] | None = None
        self.twin_days: deque[dict[str, Any]] = deque(maxlen=7)
        """Per local day: measured (current system) against the twin (OPDRACHT-tweeling-soc-profiel §2.2)."""
        self._twin_carry: dict[str, Any] | None = None
        self._twin_eur = [0.0, 0.0]
        """Grid cost (€) since the start, measured (current system) and ZEPHYR's twin (OPEN 2.13)."""
        self.twin_content_value: float | None = None
        """€ per kWh left in the battery at the end of the day (average import price × efficiency):
        values the difference in content so the twin cannot win by leaving the battery emptier."""
        """The part of today from before a restart (OPDRACHT-tweeling-drift-dagtotalen §B): sums and content at 00:00."""
        self._twin_resyncs_kept: list[dict[str, Any]] = []
        self.twin_self_use_w = 0.0
        """Own use of all sets together (W), shared over the twins (§A)."""
        self._twin_empty: deque[tuple[float, float]] = deque()
        """(time, seconds) the twin was empty while the house asked for power, the last 24 h."""

    def enable_twin(self) -> None:
        """Shadow mode: work with a virtual set that follows ZEPHYR's commands (core/twin.py)."""
        self._twins = {}
        self._twin_numbers: dict[str, int] = {}
        self.controller.trust_commands = True

    def set_live(self, live: bool, now: float, sets: Sequence[SetView]) -> None:
        """Switch between shadow mode (twin) and live control (PLAN-M4b §2.2).

        Going live: the controller continues from the measured power of the sets (B35) and the
        write bookkeeping starts over, so the first real command is not suppressed by what the
        twin was told. Back to shadow: a fresh twin. The counters stay (B33): they cover the
        last hour and 24 hours whatever the mode, and the flash safety net needs them.
        """
        measured = sum(v.report.ac_exchange for v in sets if v.report is not None and v.online)
        self._sets = {key: _SetState(counters=state.counters, adopt=live) for key, state in self._sets.items()}
        self.adopted = {}
        self.first_commands = {}
        self._adopt_new = live
        if live:
            for view in sets:
                self._sets.setdefault(view.key, _SetState(adopt=True))
                if view.report is not None and view.online:
                    self._adopt(self._sets[view.key], view, now)
        self.tally_virtual = GridTally()
        self._twin_reset()
        self.distributor.reset()  # M7c: the first step takes over the sets that really run (B35)
        if live:
            self._twins = None
            self.controller.startup_time = None  # live waits for the set to reach (wait_for_reach)
            self._real_battery = None
            self._battery_history.clear()
            self._twin_p1_at = self._twin_real_at_p1 = None
            # Live: work from the measured power of the set and wait until it has reached each
            # command (controller ``wait_for_reach``). Trusting the last command instead doubled
            # every start: a set starting from 0 W needs ~9 s before power flows, so after the
            # settle time P1 still showed the full demand and ZEPHYR added it again (seen live
            # 25-11: 520 -> 1030 -> 1290 W, export, then 0 W). Shifting P1 by a fixed 1.5 s to
            # match the report (0.5.3) did not fit either: the report lag varies (0-3 s).
            self._align_p1 = False
            self._grid_history.clear()
            self.controller.extra_settle = 0.0
            self.controller.trust_commands = False
            self.controller.wait_for_reach = True
            self.controller.take_over(measured, now)
        else:
            self._align_p1 = False
            self.controller.wait_for_reach = False
            self.enable_twin()
            self.controller.reset(now)

    @property
    def twin_enabled(self) -> bool:
        return self._twins is not None

    def _virtual_p1(self, now: float, measured: float, new_sample: bool) -> float:
        """The grid with the twin instead of the real set, at the moment of the P1 measurement.

        The P1 is taken at ``now - twin_delay`` (the moment the real report shows). A slow
        meter (DSMR 4, every 10 s) has no measurement at that moment: the newest one before it
        can be up to an interval older. The real battery and the twin are taken at the moment
        of that measurement too, not now: otherwise a step of the current controller in between
        makes the virtual P1 jump (OPDRACHT-p1-profiel §7.2). A repeat of the same value is not
        a new measurement and keeps the moment of the one it repeats.
        """
        assert self._twins is not None
        if new_sample or not self._p1_history:
            self._p1_history.append((now, measured))
        if self._real_battery is None:
            return measured
        at = now - self.settings.twin_delay
        t_p1, p1 = self._p1_history[0]
        for t, value in self._p1_history:
            if t <= at:
                t_p1, p1 = t, value
            else:
                break
        # The real report that shows the moment of the measurement: received twin_delay later.
        real = self._battery_history[0][1] if self._battery_history else self._real_battery
        for t, value in self._battery_history:
            if t <= t_p1 + self.settings.twin_delay:
                real = value
            else:
                break
        self._twin_p1_at, self._twin_real_at_p1 = t_p1, real
        # The controller waits this much longer after a command: the effect shows that much later.
        self.controller.extra_settle = self.settings.twin_delay
        twin = sum(t.power_at(now, t_p1) for t in self._twins.values())
        return p1 - real + twin

    def twin_alignment(self, now: float) -> dict[str, float] | None:
        """For the decision: the real battery the virtual P1 used and the age of that P1 measurement."""
        if self._twins is None or self._twin_p1_at is None or self._twin_real_at_p1 is None:
            return None
        return {"battery_real_at_p1": round(self._twin_real_at_p1), "p1_age_s": round(now - self._twin_p1_at, 1)}

    def _twin_power(self, now: float) -> float:
        assert self._twins is not None
        return sum(t.advance(now) for t in self._twins.values())

    # --- inputs ---------------------------------------------------------

    def update_settings(self, settings: Settings) -> None:
        self.settings = settings.validated()
        self.grid_guard.configure(self.settings.main_fuse, self.settings.fuse_margin, self.settings.max_grid_import)
        self.controller.settings = self.settings
        self.grid_filter.settings = self.settings
        self.distributor.swap_kwh = self.settings.swap_kwh
        self.distributor.min_share = (self.settings.min_for(-1), self.settings.min_for(1))
        self.distributor.all_active, self.distributor.equal_power = self.settings.all_sets_active, self.settings.equal_power
        self.distributor.preferred = self.settings.preferred_set
        self.pulsing.step_threshold = self.settings.step_threshold
        for state in self._sets.values():
            state.limits_checked = False

    def set_mode(self, mode: Mode, now: float) -> None:
        if mode is not self.mode:
            self.mode = mode
            self.controller.reset(now)

    def p1_reported(self, now: float, value: float) -> None:
        """Every report of the P1 entity, also when the value did not change.

        Any report shows the source is alive (staleness). The meter's real
        interval is measured between changes of the value: some integrations
        re-report the same value much more often than the meter sends a new
        one (seen: every 0.4 s for a meter with a new value every 10 s).
        """
        measured = value
        # The meter's interval comes from the measured value: the twin changes the virtual one.
        changed = self._p1_measured is None or measured != self._p1_measured
        if self._twins is not None:
            self.tally_measured.add(now, measured)
            new_sample = changed or self._p1_interval is None or self._p1_sample_at is None or now - self._p1_sample_at >= self._p1_interval
            value = self._virtual_p1(now, measured, new_sample)
            self.tally_virtual.add(now, value)
        if changed:
            if self._p1_changed_at is not None:
                gap = now - self._p1_changed_at
                if 0 < gap < 120:
                    self._p1_gaps.append(gap)
                    # A steady value skips changes (gaps of 2x, 3x the interval), so take a low
                    # quantile of the recent gaps rather than the mean.
                    ordered = sorted(self._p1_gaps)
                    self._p1_interval = ordered[len(ordered) // 4]
            self._p1_changed_at = now
            self.p1_profile.update(now, self._p1_interval, len(self._p1_gaps))
            self.grid_filter.step_enabled = self.p1_profile.step_filter
        # A new sample: a changed value, or the same value after a full meter interval
        # (the load can really be constant). Repeats in between add nothing.
        if changed or self._p1_interval is None or self._p1_sample_at is None or now - self._p1_sample_at >= self._p1_interval:
            self._p1_seq += 1
            self._p1_sample_at = now
            # §1: the exclusion is taken out before the filter, lined up with this P1 (§2): the
            # filter and the controller see the same, and an appliance that steps with the P1
            # gives no step.
            if self._stepped:  # the meter is known from a step
                self._aligned = self.aligner.update(now, self._excluded_load, value - self._battery_last)
            self.grid_filter.update(now, value - self._aligned)
        self._p1_value = value
        self._p1_measured = measured
        self._p1_at = now
        wall = self.wall_of(now)
        if wall is not None:
            day = self.day_of(now)
            self.peak.observe(wall, None if day is None else day[:7], value)

    # --- the step ---------------------------------------------------------

    def step(
        self,
        now: float,
        sets: Sequence[SetView],
        *,
        discharge_blocked: bool = False,
        plan_action: PlanAction | None = None,
        excluded_load: float = 0.0,
        export_blocked: bool | None = None,
        phases: Sequence[PhaseReading] | None = None,
        report_age: float | None = None,
    ) -> StepResult:
        """One control step.

        Zero-meter control delivers what the battery has and charges only from solar surplus,
        whatever the prices (1-12; the price window and reserve of PLAN-M4b §2.6 are gone).
        ``plan_action``: the planner's action for now
        (mode Dynamic Forecasting; None = no plan, zero on the meter). ``excluded_load``: power (W)
        of a load the battery may not feed (B41, the air conditioner while heating); zero-meter
        control does not deliver for it. ``export_blocked``: block (True) or allow (False) the
        export of the sets' surplus solar (``gridReverse``) at a negative export price; None =
        ZEPHYR does not manage it. Under H0 the solar surplus is not stored (the planner chose to
        export it, scan #8); the engine no longer judges that itself. ``phases``: current, power and voltage
        per phase for the grid guard while charging from the grid (OPDRACHT-max-vermogen-en-netgrens B).
        """
        s = self.settings
        self._now = now
        self._export_blocked = export_blocked
        self._price_block = None
        self._plan = plan_action if self.mode is Mode.FORECAST else None
        self._excluded_load = max(0.0, excluded_load)
        self._excluded_now = 0.0
        self._stepped = True
        if self._plan is PlanAction.HOLD:
            self._price_block = Reason(ReasonCode.PLAN_HOLD)
        elif self._plan is PlanAction.HOLD_EXPORT:
            self._price_block = Reason(ReasonCode.PLAN_HOLD_EXPORT)
        if self._twins is not None:
            sets = self._twin_views(now, sets)
        for view in sets:
            state = self._sets.setdefault(view.key, _SetState(adopt=self._adopt_new))
            self._update_flags(state, view)
            if view.report is not None and view.online:
                day = self.day_of(now)
                state.counters.observe_ac_status(view.report.ac_status, now, day)
                r = view.report
                pack_state = r.pack_state
                state.counters.observe_pack_state(
                    None if pack_state is None else int(pack_state),
                    now,
                    day,
                    power=r.battery_power_ac,
                    limits=(r.input_limit, r.output_limit),
                    detail={
                        "soc": r.soc,
                        "ac_mode": None if r.ac_mode is None else int(r.ac_mode),
                        "charge_w": r.charge_power_ac,
                        "deliver_w": r.deliver_power_ac,
                        "battery_dc_w": None if r.battery_power_dc is None else round(r.battery_power_dc),
                    },
                )
        usable = [v for v in sorted(sets, key=lambda v: v.number) if self._usable(v)]
        primary = usable[0] if usable else None
        # M7c: the distributor shares over the sets, in shadow mode (the twins) and live (measured).
        self._group = usable if len(usable) > 1 else None
        if self._twins is None:
            self.controller.startup_time = self._learned_startup(usable)

        # Scan #16: the calibration rest blocks at once; the delay is for the price block only.
        blocked = discharge_blocked or self._blocked(now, self._price_block is not None)
        if self._started is None:
            self._started = now
        # Before the first P1 report, count from the start: no standby command right after a restart.
        waiting_for_p1 = self.mode in ZERO_METER_MODES and self._p1_at is None and now - self._started <= s.p1_lost_after
        p1_age = None if self._p1_at is None else now - self._p1_at
        meter = self._p1_interval or 0.0
        # Until the meter's interval is known, only a lost P1 counts (no 0 W after 10 s at start-up).
        stale_after = max(s.p1_stale_after, 3 * meter) if self._p1_interval is not None else s.p1_lost_after
        # Many P1 sensors only report a change. A grid that is exactly balanced (often 0 W
        # when import and export are both 0.000 kW) then stays silent. That is not a stale
        # meter: hold the setpoint a little longer (p1_balanced_silence).
        if self._p1_measured is not None and abs(self._p1_measured) <= s.deadband:
            stale_after = max(stale_after, s.p1_balanced_silence)
        lost_after = max(s.p1_lost_after, 6 * meter)
        p1_ok = p1_age is not None and p1_age <= stale_after
        total = 0
        finished = False
        all_standby = False
        reason: Reason

        if self.mode is Mode.STANDBY:
            all_standby = True
            reason = Reason(ReasonCode.STANDBY_MODE)
            self.controller.reset(now)
        elif primary is None or primary.report is None:
            reason = self._no_set_reason(sets)
            self.controller.reset(now)
        elif self.mode in (Mode.FAST_CHARGE, Mode.FAST_DISCHARGE):
            total, reason, finished = self._fast(primary, blocked)
            self.controller.reset(now)
        elif waiting_for_p1:
            reason = Reason(ReasonCode.P1_MISSING)
            self.controller.reset(now)
        elif p1_age is None:
            all_standby = True
            reason = Reason(ReasonCode.P1_MISSING)
            self.controller.reset(now)
        elif p1_age > lost_after:
            all_standby = True
            reason = Reason(ReasonCode.P1_LOST, {"age": round(p1_age)})
            self.controller.reset(now)
        elif not p1_ok and (fixed := self._p1_fixed(now, p1_age, report_age, usable)) is not None:
            total, reason = fixed
        elif not p1_ok and (probe := self._p1_probe(now, p1_age, report_age, usable)) is not None:
            total, reason = probe
        elif not p1_ok:
            reason = Reason(ReasonCode.P1_STALE, {"age": round(p1_age)})
            self.controller.reset(now)
            if not self._stale:
                self._stale_events.append(now)
            self._stale = True
        elif self._p1_interval is not None and self._p1_interval > s.too_slow_p1_interval:
            reason = Reason(ReasonCode.P1_TOO_SLOW, {"interval": round(self._p1_interval)})
            self.controller.reset(now)
        elif self.mode is Mode.FORECAST:
            total, reason = self._forecast(now, primary, usable, blocked)
            total, reason = self._shave_peak(now, total, reason, primary, usable, discharge_blocked)
        else:
            total, reason = self._zero_meter(now, primary, usable, blocked)
            total, reason = self._shave_peak(now, total, reason, primary, usable, discharge_blocked)
        if reason.code not in (ReasonCode.PEAK_SHAVING, ReasonCode.PEAK_EXCEEDED) and not reason.params.get("peak"):
            self.peak.applied(0.0, 0.0)
        total, reason = self._guard_grid(now, total, reason, usable, phases or ())
        if self.mode is Mode.FORECAST and total and reason.code in (ReasonCode.PLAN_CHARGE, ReasonCode.PLAN_EXPORT):
            self._fixed = total
        elif reason.code not in (ReasonCode.P1_PROBE, ReasonCode.P1_HOLD_FIXED):
            self._fixed = None
        if reason.code is not ReasonCode.P1_STALE:
            self._stale = False
        if self._probe is not None and reason.code is not ReasonCode.P1_PROBE:
            if self._probe.get("result") is None and not p1_ok:  # §2.6: no answer, the fixed setpoint is held on
                self._probe["result"] = "stale"
                self._probes.append((now, "stale"))
                self.probe_seq += 1
            if self._probe.get("result") is None and p1_ok:
                self._probe["result"] = "alive"
                self._probes.append((now, "alive"))
                self.probe_seq += 1
            self.last_probe_fixed = bool(self._probe.get("fixed"))
            self._probe = None
        # §2.6: holding plan L or X on a silent P1 (or its probe) goes on with the same block.
        held = self._fixed is not None and (reason.code is ReasonCode.P1_HOLD_FIXED or bool(reason.params.get("fixed")))
        charge_code = ReasonCode.PLAN_CHARGE if not held else reason.code
        export_code = ReasonCode.PLAN_EXPORT if not (held and total < 0) else reason.code
        if self.mode is not Mode.FORECAST or total <= 0 or reason.code is not charge_code:
            self._stop_grid_charge(now)
        if self.mode is not Mode.FORECAST or reason.code is not export_code:
            if self._exporting:
                self._export_stopped = now  # scan #15: L waits after X too
            self._exporting = False

        targets = {v.key: 0 for v in sets}
        group = self._group
        if group is not None and reason.code is ReasonCode.RECHARGE_MIN and self._recharge:
            self.distributor.reset()
            targets.update(self._recharge)
        elif group is not None and not all_standby and not waiting_for_p1:
            # Peak shaving delivers also when the plan holds (§3): only the real blocks count then.
            shaving = reason.code in (ReasonCode.PEAK_SHAVING, ReasonCode.PEAK_EXCEEDED)
            targets.update(self._distribute(now, total, group, reason, discharge_blocked if shaving else blocked))
        else:
            self.distributor.reset()
            if primary is not None and total:
                targets[primary.key] = total
        if self.controller.followed_battery and primary is not None:
            # Shadow mode: the set already runs at this power, so nothing would be written.
            for view in group or [primary]:
                self._sets.setdefault(view.key, _SetState(adopt=self._adopt_new)).last_power = targets[view.key]
            self.controller.followed_battery = False
        # While waiting for the first P1 report, leave the sets as they are.
        commands = [] if waiting_for_p1 else self._commands(now, sets, targets, all_standby)
        if self._twins is not None:
            for cmd in commands:
                if cmd.key in self._twins:
                    self._twins[cmd.key].apply(now, cmd.props)
        action = Action.HOLD if waiting_for_p1 else self._action(total, reason)
        self.last_reason = reason.code
        return StepResult(
            mode=self.mode,
            action=action,
            reason=reason,
            setpoint=total,
            targets=targets,
            commands=tuple(commands),
            grid_power=self._p1_value,
            p1_ok=p1_ok,
            p1_interval=None if self._p1_interval is None else round(self._p1_interval, 1),
            mode_finished=finished,
            battery_power=sum(v.report.ac_exchange for v in sets if v.report is not None and v.online),
            measured_grid_power=self._p1_measured,
        )

    def peak_view(self, wall: float) -> dict[str, Any]:
        """Quarter peak shaving now (diagnostics, panel)."""
        return self.peak.view(wall, self._p1_value)

    def _shave_peak(
        self, now: float, total: int, reason: Reason, primary: SetView, usable: Sequence[SetView], discharge_blocked: bool
    ) -> tuple[int, Reason]:
        """OPDRACHT-capaciteitstarief §3: keep the quarter average under the target. Lowers grid
        charging first, then lets the battery deliver, also when the plan holds. Charging keeps its
        reason (with ``peak``), so plan L does not restart; delivering gets ``peak_shaving``."""
        wall = self.wall_of(now)
        grid = self._p1_value
        if wall is None or grid is None or not self.peak.enabled:
            return total, reason
        battery = sum(v.report.ac_exchange for v in usable if v.report is not None)
        ceiling = self.peak.ceiling(wall, grid, battery)
        if ceiling is None or total <= ceiling:
            return total, reason
        target = round(self.peak.target_kw(), 2)
        if ceiling >= 0 and reason.code in (ReasonCode.PLAN_CHARGE, ReasonCode.FAST_CHARGE):
            limited = int(ceiling) // 10 * 10
            self.peak.applied(total, limited)
            return limited, Reason(reason.code, {**reason.params, "power": limited, "peak": target})
        _, deliver, _ = self._group_limits(primary, discharge_blocked)
        floor = -(int(deliver) // 10 * 10)
        limited = max(math.floor(ceiling / 10) * 10, floor)
        # Why a quarter that goes over could not be held (the card's "Mislukt").
        self.peak.limit_reason = "empty" if deliver <= 0 else "max_power" if limited == floor else self.peak.limit_reason
        if limited >= total:
            return total, reason
        self.peak.applied(total, limited)
        self.controller.reset(now)
        code = ReasonCode.PEAK_EXCEEDED if self.peak.missed else ReasonCode.PEAK_SHAVING
        return limited, Reason(code, {"power": abs(limited), "target": target})

    def _guard_grid(
        self, now: float, total: int, reason: Reason, usable: Sequence[SetView], phases: Sequence[PhaseReading]
    ) -> tuple[int, Reason]:
        """While charging from the grid (plan L, fast charging): stay below the main fuse (and the
        grid import limit); the grid guard lowers the charging power (OPDRACHT-max-vermogen-en-netgrens B)."""
        guard = self.grid_guard
        fixed = reason.code is ReasonCode.P1_HOLD_FIXED or bool(reason.params.get("fixed"))  # §2.6
        self._set_caps = {}
        if total <= 0 or (reason.code not in (ReasonCode.PLAN_CHARGE, ReasonCode.FAST_CHARGE) and not fixed):
            guard.reset()
            return total, reason
        by_phase = self._phase_groups(usable, phases)
        if by_phase is not None:
            return self._guard_phases(now, total, reason, usable, phases, by_phase)
        charging = sum(max(v.report.ac_exchange, 0.0) for v in usable if v.report is not None)
        cap = guard.step(now, phases, self._p1_measured, charging, self.day_of(now))
        guard.release(float(total))
        if cap is None or total <= cap:
            return total, reason
        limited = int(cap) // 10 * 10
        params = {**reason.params, "power": limited, "grid_limit": round(guard.limit_a, 1)}
        return limited, Reason(reason.code, params)

    def _phase_groups(self, usable: Sequence[SetView], phases: Sequence[PhaseReading]) -> dict[str, list[SetView]] | None:
        """Sets per phase when the phases are known and measured (three readings in A); the sets
        with an unknown phase go to the busiest phase (worst case, §7.3). None: guard the total."""
        amps = [p.amps() for p in phases[:3]]
        if len(amps) < 3 or any(a is None for a in amps) or not any(v.phase in PHASES for v in usable):
            return None
        busiest = PHASES[max(range(3), key=lambda i: amps[i] or 0.0)]
        groups: dict[str, list[SetView]] = {p: [] for p in PHASES}
        for v in usable:
            groups[v.phase if v.phase in PHASES else busiest].append(v)
        return groups

    def _guard_phases(
        self,
        now: float,
        total: int,
        reason: Reason,
        usable: Sequence[SetView],
        phases: Sequence[PhaseReading],
        groups: Mapping[str, list[SetView]],
    ) -> tuple[int, Reason]:
        """Per phase: only the sets on an overloaded phase charge less; each set's share of its
        phase's cap goes to the distributor."""
        guard = self.grid_guard
        charging = {p: sum(max(v.report.ac_exchange, 0.0) for v in vs if v.report is not None) for p, vs in groups.items()}
        caps = guard.step_phases(now, phases, charging, self.day_of(now))
        if not caps:
            return total, reason
        possible = 0.0
        for name, vs in groups.items():
            limits = {v.key: self._limits(v, False)[0] for v in vs}
            room = sum(limits.values())
            if name in caps:
                for key, own in limits.items():
                    self._set_caps[key] = caps[name] * own / room if room > 0 else 0.0
                possible += min(caps[name], room)
            else:
                possible += room
        if total <= possible:
            return total, reason
        limited = int(possible) // 10 * 10
        params = {**reason.params, "power": limited, "grid_limit": round(guard.limit_a, 1), "phases": sorted(caps)}
        return limited, Reason(reason.code, params)

    def _twin_views(self, now: float, sets: Sequence[SetView]) -> list[SetView]:
        """The real sets with their battery swapped for the twin; remembers the real power."""
        assert self._twins is not None
        if self._real_at is not None and self._real_battery is not None and 0 < now - self._real_at < 120:
            wh = self._real_battery * (now - self._real_at) / 3600
            self._real_wh[0 if wh > 0 else 1] += abs(wh)
        if self._twin_day is not None and self._real_at is not None and self.twin_empty_now():
            gap = now - self._real_at
            if 0 < gap < 120 and (self._p1_value or 0.0) > 50:
                self._twin_empty.append((now, gap))
        while self._twin_empty and now - self._twin_empty[0][0] > 86400:
            self._twin_empty.popleft()
        self._real_at = now
        self._real_battery = sum(v.report.ac_exchange for v in sets if v.report is not None and v.online)
        self._real_power = {v.key: v.report.ac_exchange for v in sets if v.report is not None and v.online}
        self._real_reports = {v.key: v.report for v in sets if v.report is not None and v.online}
        self._battery_history.append((now, self._real_battery))
        while self._battery_history and now - self._battery_history[0][0] > BATTERY_HISTORY_FOR:
            self._battery_history.popleft()
        out: list[SetView] = []
        adopted = 0.0
        for v in sets:
            if v.report is None or not v.online:
                out.append(v)
                continue
            twin = self._twins.get(v.key)
            if twin is None:
                twin = self._twins[v.key] = TwinSet(self.settings)
                # A fresh twin (start, restart, back to shadow) runs as the real set does now,
                # like live takes over (B35): before it stood at 0 W and waited for a start while
                # the house used 2 kW (4-12, 14 s after a restart).
                if abs(v.report.ac_exchange) >= TWIN_ADOPT_W:
                    twin.adopt(now, v.report.ac_exchange)
                    adopted += v.report.ac_exchange
            twin.settings = self.settings
            twin.capacity_kwh = v.capacity_kwh
            twin.self_use_w = self.twin_self_use_w / max(1, len(sets))
            if hasattr(self, "_twin_numbers"):
                self._twin_numbers[v.key] = v.number
            twin.startup_time = startup_time(v.report.product)
            out.append(replace(v, report=twin.view(v.report, now, self.clock())))
        if adopted and self.controller.setpoint == 0:
            self.controller.take_over(round(adopted), now)
        # The controller waits as long as the slowest twin takes to start (same model as the twin).
        measured = [t for v in sets if v.report is not None and (t := startup_time(v.report.product)) is not None]
        self.controller.startup_time = max(measured) if measured else None
        self._twin_day_roll(now, sets)
        return out

    @property
    def deliberate_grid_charge(self) -> bool:
        """Charging from the grid on purpose: fast charge, a planned grid charge or the price reserve."""
        last = self.last_reason
        return self.mode is Mode.FAST_CHARGE or self._grid_charging or (last is not None and last in DELIBERATE_CHARGE)

    def twin_soc(self) -> float | None:
        """The twins' own SOC (capacity-weighted), None when not known or not in shadow mode."""
        if self._twins is None:
            return None
        known = [t for t in self._twins.values() if t.soc is not None]
        capacity = sum(t.capacity_kwh for t in known)
        return sum(t.energy_kwh or 0.0 for t in known) / capacity * 100 if capacity > 0 else None

    def twin_empty_now(self) -> bool:
        """A twin with its own SOC is at the minimum."""
        assert self._twins is not None
        return any(t.soc is not None and t.soc <= self.settings.min_soc + 0.5 for t in self._twins.values())

    def _twin_totals(self, sets: Sequence[SetView]) -> dict[str, float]:
        assert self._twins is not None
        real = [v for v in sets if v.report is not None and v.online and v.capacity_kwh > 0]
        return {
            "import_wh_measured": self.tally_measured.import_wh,
            "export_wh_measured": self.tally_measured.export_wh,
            "import_wh_zephyr": self.tally_virtual.import_wh,
            "export_wh_zephyr": self.tally_virtual.export_wh,
            "charged_wh_measured": self._real_wh[0],
            "delivered_wh_measured": self._real_wh[1],
            "charged_wh_zephyr": sum(t.charged_wh for t in self._twins.values()),
            "delivered_wh_zephyr": sum(t.delivered_wh for t in self._twins.values()),
            "content_kwh_measured": sum(v.report.soc / 100 * v.capacity_kwh for v in real if v.report is not None),
            "content_kwh_zephyr": sum(t.energy_kwh or 0.0 for t in self._twins.values()),
            "cost_eur_measured": self._twin_eur[0],
            "cost_eur_zephyr": self._twin_eur[1],
        }

    def add_twin_cost(self, measured_eur: float, zephyr_eur: float) -> None:
        """Grid cost of a closed quarter: the current system's (measured) and the twin's."""
        self._twin_eur[0] += measured_eur
        self._twin_eur[1] += zephyr_eur

    def _twin_day_roll(self, now: float, sets: Sequence[SetView]) -> None:
        """Close the day at local midnight (§2.2) and set the twins equal to the real sets (§2.1)."""
        day = self.day_of(now)
        if day is None:
            return
        totals = self._twin_totals(sets)
        self._twin_last_totals = totals
        if self._twin_day is None:
            self._twin_day, self._twin_day_start = day, totals
            carry = self._twin_carry
            if carry is not None and carry.get("day") != day:  # stopped on an earlier day: keep it as it was
                if all(d.get("day") != carry.get("day") for d in self.twin_days):
                    self.twin_days.append({**carry, "complete": False, "restarted": True})
                self._twin_carry = None
            return
        if day == self._twin_day:
            return
        self.twin_days.append(self._twin_day_view(self._twin_day, totals, complete=True))
        self._twin_carry = None
        assert self._twins is not None
        reports = {v.key: v.report for v in sets if v.report is not None and v.online}
        for key, twin in self._twins.items():
            report = reports.get(key)
            if report is not None:
                twin.resync(report, "midnight", self.clock())
        self._twin_day, self._twin_day_start = day, self._twin_totals(sets)
        self._twin_last_totals = self._twin_day_start

    def _twin_day_view(self, day: str, end: Mapping[str, float], complete: bool) -> dict[str, Any]:
        start = self._twin_day_start or end
        carry = self._twin_carry if self._twin_carry is not None and self._twin_carry.get("day") == day else None
        out: dict[str, Any] = {"day": day, "complete": complete}
        for key, value in end.items():
            if key.startswith("content_"):
                first = carry.get(f"{key}_start") if carry is not None else None
                out[f"{key}_start"] = round(first if isinstance(first, int | float) else start[key], 3)
                out[f"{key}_end"] = round(value, 3)
            else:
                before = float(carry.get(key) or 0.0) if carry is not None else 0.0
                out[key] = round(value - start.get(key, 0.0) + before, 4 if key.startswith("cost_") else 1)
        if carry is not None:
            out["restarted"] = True
        # A twin that ends emptier "wins" on import: the difference in content, to correct for.
        out["content_diff_kwh"] = round(
            (out["content_kwh_zephyr_end"] - out["content_kwh_zephyr_start"])
            - (out["content_kwh_measured_end"] - out["content_kwh_measured_start"]),
            3,
        )
        worth = self.twin_content_value
        if worth is not None:
            # OPEN 2.13: what the twin left in the battery more (or less) is worth that much later.
            corrected = out["cost_eur_zephyr"] - out["content_diff_kwh"] * worth
            out["content_value_eur_kwh"] = round(worth, 4)
            out["cost_eur_zephyr_corrected"] = round(corrected, 4)
            out["saving_eur"] = round(out["cost_eur_measured"] - corrected, 4)
        return out

    def twin_summary(self) -> dict[str, Any] | None:
        """Grid import/export since the start: measured (current system) and virtual (ZEPHYR)."""
        if self._twins is None:
            return None
        return {
            "import_wh_measured": round(self.tally_measured.import_wh, 1),
            "export_wh_measured": round(self.tally_measured.export_wh, 1),
            "import_wh_zephyr": round(self.tally_virtual.import_wh, 1),
            "export_wh_zephyr": round(self.tally_virtual.export_wh, 1),
            "battery_w_real": round(self._real_battery or 0.0),
            "battery_w_twin": round(sum(t.power for t in self._twins.values())),
            **self._twin_soc_summary(),
        }

    def _twin_soc_summary(self) -> dict[str, Any]:
        """Own SOC of the twin, its resyncs and the day comparison (OPDRACHT-tweeling-soc-profiel)."""
        assert self._twins is not None
        known = [t for t in self._twins.values() if t.soc is not None]
        capacity = sum(t.capacity_kwh for t in known)
        energy = sum(t.energy_kwh or 0.0 for t in known)
        resyncs = sorted([*self._twin_resyncs_kept, *(r for t in self._twins.values() for r in t.resyncs)], key=lambda r: str(r.get("at")))
        days = list(self.twin_days)
        if self._twin_day is not None and self._twin_last_totals is not None:
            days.append(self._twin_day_view(self._twin_day, self._twin_last_totals, complete=False))
        return {
            "soc_twin": round(energy / capacity * 100, 1) if capacity > 0 else None,
            "energy_twin_kwh": round(energy, 3) if capacity > 0 else None,
            "empty_s_24h": round(sum(s for _, s in self._twin_empty)),
            "resyncs": resyncs[-10:],
            "days": days,
            "sets": [
                {"set": self._twin_numbers.get(key), **t.efficiency(self._real_at or 0.0)}
                for key, t in sorted(self._twins.items(), key=lambda kv: self._twin_numbers.get(kv[0], 0))
            ],
        }

    def twin_export(self) -> dict[str, Any] | None:
        """What a restart should keep of the twin (§B): the closed days, the resyncs and today so far."""
        if self._twins is None:
            return None
        today = None
        if self._twin_day is not None and self._twin_last_totals is not None:
            today = self._twin_day_view(self._twin_day, self._twin_last_totals, complete=False)
        resyncs = sorted([*self._twin_resyncs_kept, *(r for t in self._twins.values() for r in t.resyncs)], key=lambda r: str(r.get("at")))
        return {"days": list(self.twin_days), "today": today, "resyncs": resyncs[-20:]}

    def twin_restore(self, data: Any) -> None:
        """After a restart: the closed days, the resyncs, and today continues where it was (§B)."""
        if self._twins is None or not isinstance(data, Mapping):
            return
        days = [d for d in data.get("days") or [] if isinstance(d, Mapping) and d.get("day")]
        known = {d["day"] for d in self.twin_days}
        merged = sorted([*[dict(d) for d in days if d["day"] not in known], *self.twin_days], key=lambda d: d["day"])
        self.twin_days.clear()
        self.twin_days.extend(merged[-7:])
        self._twin_resyncs_kept = [dict(r) for r in data.get("resyncs") or [] if isinstance(r, Mapping)][-20:]
        today = data.get("today")
        if isinstance(today, Mapping) and today.get("day"):
            self._twin_carry = dict(today)

    # --- parts --------------------------------------------------------------

    def _usable(self, v: SetView) -> bool:
        r = v.report
        return v.online and v.enabled and r is not None and not r.fault and not r.calibrating and not r.bypass

    def _no_set_reason(self, sets: Sequence[SetView]) -> Reason:
        if any(v.online and v.report is not None and v.report.calibrating for v in sets):
            return Reason(ReasonCode.CALIBRATING)
        return Reason(ReasonCode.NO_SET)

    def _update_flags(self, state: _SetState, view: SetView) -> None:
        r = view.report
        if r is None or not view.online:
            return
        s = self.settings
        if r.soc >= s.max_soc - 0.5 or r.soc_limit_charge_stopped:
            state.full = True
        elif r.soc <= s.max_soc - 2:
            state.full = False
        if r.soc <= s.min_soc + 0.5 or r.soc_limit_discharge_stopped:
            state.empty = True
        elif r.soc >= s.min_soc + 2:
            state.empty = False

    def _blocked(self, now: float, requested: bool) -> bool:
        if not requested:
            self._block_since = None
            return False
        if self._block_since is None:
            self._block_since = now
        return now - self._block_since >= self.settings.discharge_block_delay

    def _limits(self, view: SetView, blocked: bool) -> tuple[float, float, Reason | None]:
        """Max charge and deliver power for this set now, and why one is 0."""
        r = view.report
        assert r is not None
        state = self._sets[view.key]
        # Per set only the set's own maximum; the setting is a total (see _group_limits).
        charge = float(min(x for x in (r.charge_max_limit, 2400) if x is not None))
        deliver = float(min(x for x in (r.inverse_max_power, 2400) if x is not None))
        why: Reason | None = None
        temp = r.max_pack_temperature
        if not charging_allowed_by_temperature(r.product, temp):
            charge = 0.0
            why = Reason(ReasonCode.TEMPERATURE, {"temp": temp})
        if not delivering_allowed_by_temperature(r.product, temp):
            deliver = 0.0
            why = Reason(ReasonCode.TEMPERATURE, {"temp": temp})
        if state.full:
            charge = 0.0
        if state.empty:
            deliver = 0.0
        if view.own_max_charge is not None:
            charge = min(charge, float(view.own_max_charge))
        if view.own_max_deliver is not None:
            deliver = min(deliver, float(view.own_max_deliver))
        if view.calibrating:
            deliver = 0.0
            why = why or Reason(ReasonCode.CALIBRATING)
        if view.own_min_soc is not None and r.soc <= view.own_min_soc:
            deliver = 0.0  # B24: empty at its own limit; the other sets take over
        if blocked:
            deliver = 0.0
        if view.cap is not None:
            direction, cap = view.cap
            if direction < 0:
                deliver = min(deliver, cap)
            else:
                charge = min(charge, cap + max(r.solar_power, 0.0))  # the group subtracts the own solar
        return charge, deliver, why

    def _group_limits(self, primary: SetView, blocked: bool) -> tuple[float, float, Reason | None]:
        """The limits the controller works with: of the first set, or of all sets the distributor
        shares over; within the total of the settings (OPDRACHT-max-vermogen-en-netgrens A)."""
        s = self.settings
        if self._group is None:
            charge, deliver, why = self._limits(primary, blocked)
        else:
            # Scan #12: what the distributor can use: without sets it blocked after a failed start,
            # and for charging without the room the set's own solar takes.
            parts = [(v, self._limits(v, blocked)) for v in self._group]
            usable_parts = [(v, p) for v, p in parts if not self.distributor.blocked(v.key, self._now)]
            groups = self._fuse_groups()
            # The sets share circuits (B16): per circuit together within fuse × 230 V × margin, both
            # ways; by phase when nothing is filled in (OPDRACHT-groepszekering-per-fase).
            charges = within_groups(
                {v.key: max(0.0, p[0] - (v.report.solar_power if v.report is not None else 0.0)) for v, p in usable_parts}, groups
            )
            delivers = within_groups({v.key: p[1] for v, p in usable_parts}, groups)
            charge, deliver = sum(charges.values()), sum(delivers.values())
            why = next((p[2] for _, p in parts if p[2] is not None), None) if charge <= 0 or deliver <= 0 else None
        if s.max_charge_power is not None:
            charge = min(charge, float(s.max_charge_power))
        if s.max_deliver_power is not None:
            deliver = min(deliver, float(s.max_deliver_power))
        if self._group is None:
            group = self._group_cap()
            if group is not None:
                charge, deliver = min(charge, group), min(deliver, group)  # one set: only a filled-in group fuse
        return charge, deliver, why

    def _p1_fixed(self, now: float, p1_age: float, report_age: float | None, usable: Sequence[SetView]) -> tuple[int, Reason] | None:
        """OPDRACHT-p1-stil-in-balans §2.6: at a fixed setpoint (plan L or X) ZEPHYR does not control
        on the P1, so a silent meter (one that only reports a change) is no reason for 0 W. Hold the
        setpoint until ``p1_lost_after`` (the branch before this one), with one probe step towards
        less grid load first. None: the normal rules (probe in balance, ``p1_stale``).

        Only while the sets' report is fresh, they do about their setpoint (50 W or 5 %), and the
        last P1 leaves 500 W below the grid limit."""
        s = self.settings
        fixed = self._fixed
        if fixed is None or self.mode is not Mode.FORECAST or self._p1_measured is None:
            return None
        if report_age is None or report_age >= s.p1_stale_after:
            return None
        battery = sum(v.report.ac_exchange for v in usable if v.report is not None)
        probe = self._probe
        expected = probe["setpoint"] if probe is not None and probe.get("fixed") else fixed
        if abs(battery - expected) >= max(PROBE_FOLLOW_W, 0.05 * abs(expected)):
            return None
        guard = self.grid_guard
        limit = guard.limit_a * NOMINAL_V
        if guard.max_import_w is not None:
            limit = min(limit, guard.max_import_w)
        if abs(self._p1_measured) + FIXED_GRID_MARGIN_W > limit:
            return None
        step = s.p1_probe_step
        if probe is not None and probe.get("fixed"):
            if now - probe["at"] < s.p1_probe_timeout:
                return probe["setpoint"], Reason(ReasonCode.P1_PROBE, {"age": round(p1_age), "step": step, "fixed": True})
        elif self._probe_done_for != self._p1_at:
            new = fixed - step if fixed > 0 else fixed + step
            self._probe = {"at": now, "p1_at": self._p1_at, "setpoint": new, "result": None, "fixed": True}
            self._probe_done_for = self._p1_at
            return new, Reason(ReasonCode.P1_PROBE, {"age": round(p1_age), "step": step, "fixed": True})
        return fixed, Reason(ReasonCode.P1_HOLD_FIXED, {"age": round(p1_age), "power": abs(fixed)})

    def _p1_probe(self, now: float, p1_age: float, report_age: float | None, usable: Sequence[SetView]) -> tuple[int, Reason] | None:
        """OPDRACHT-p1-stil-in-balans: a meter that only reports a change stays silent when the
        grid is balanced. Before 0 W (which wakes it, and costs a stop and a start), a small
        step: if the meter answers, it works. None: no probe (``p1_stale`` as before).

        Only when the last P1 was within the dead zone around the target, the sets' report is
        fresh and they do about their setpoint. One probe per silence."""
        s = self.settings
        probe = self._probe
        if probe is not None:
            if probe["p1_at"] != self._p1_at:
                return None  # cannot happen here: a new P1 makes p1_ok
            if now - probe["at"] < s.p1_probe_timeout:
                return probe["setpoint"], Reason(ReasonCode.P1_PROBE, {"age": round(p1_age), "step": s.p1_probe_step})
            if probe.get("result") is None:
                probe["result"] = "stale"
                self._probes.append((now, "stale"))
                self.probe_seq += 1
            return None
        if self._probe_done_for == self._p1_at:
            return None  # this silence was tried already
        sp = self.controller.setpoint
        if sp == 0 or self._p1_measured is None or report_age is None or report_age >= s.p1_stale_after:
            return None
        target = s.target_grid_deliver if sp < 0 else s.target_grid_charge
        if abs(self._p1_measured - target) > s.deadband and abs(self._p1_measured) > s.deadband:
            return None  # the last value was not balanced: a real silence
        battery = sum(v.report.ac_exchange for v in usable if v.report is not None)
        if abs(battery - sp) >= PROBE_FOLLOW_W:
            return None
        # Less delivering (or less charging): the meter goes towards import and must answer.
        step = s.p1_probe_step
        new = sp + step if sp < 0 else sp - step
        if (new < 0) != (sp < 0) and new != 0:
            new = 0
        self._probe = {"at": now, "p1_at": self._p1_at, "setpoint": new, "result": None}
        self._probe_done_for = self._p1_at
        self.controller.setpoint = new  # the controller goes on from the probe when the meter answers
        return new, Reason(ReasonCode.P1_PROBE, {"age": round(p1_age), "step": step})

    def _learned_startup(self, usable: Sequence[SetView]) -> float | None:
        """M7c §9: live, the controller waits as long as the slowest set takes to start: its learned
        time from standby or awake, else its model's. None with one set (``settings.startup_time``)."""
        if len(usable) < 2:
            return None
        times = []
        for v in usable:
            learned = self.distributor.learned_start(v.key)
            cold = self._sets.get(v.key, _SetState()).standby
            t = learned["cold_s"] if cold else learned["awake_s"]
            if t is not None:
                times.append(t)
        return max(times) if times else None

    def _fuse_groups(self) -> list[FuseGroup]:
        """The circuits of the sets the distributor shares over (none with one set)."""
        s = self.settings
        return fuse_groups(self._group or [], s.group_fuse, s.fuse_margin)

    def _group_cap(self) -> float | None:
        """W one set alone may do (only a filled-in ``group_fuse``); with more sets see ``_fuse_groups``."""
        s = self.settings
        return None if s.group_fuse is None else s.group_fuse * NOMINAL_V * s.fuse_margin / 100

    def fuse_view(self) -> list[dict[str, Any]]:
        """For the panel: the circuits that limit the sets now (why *Samen* asks less than the sets can)."""
        numbers = {v.key: v.number for v in self._group or []}
        return [g.view(numbers) for g in self._fuse_groups()]

    def _all_full(self, primary: SetView) -> bool:
        return all(self._sets[v.key].full for v in self._group or [primary])

    def _all_empty(self, primary: SetView) -> bool:
        return all(self._sets[v.key].empty for v in self._group or [primary])

    def _fast(self, view: SetView, blocked: bool) -> tuple[int, Reason, bool]:
        s = self.settings
        r = view.report
        assert r is not None
        charge, deliver, why = self._group_limits(view, blocked)
        if self.mode is Mode.FAST_CHARGE:
            if self._all_full(view):
                return 0, Reason(ReasonCode.FULL, {"soc": round(r.soc)}), True
            if charge <= 0 and why is not None:
                return 0, why, False
            return int(charge) // 10 * 10, Reason(ReasonCode.FAST_CHARGE, {"soc": round(s.max_soc)}), False
        if self._all_empty(view):
            return 0, Reason(ReasonCode.EMPTY, {"soc": round(r.soc)}), True
        if deliver <= 0:
            return 0, why or Reason(ReasonCode.BLOCKED), False
        return -(int(deliver) // 10 * 10), Reason(ReasonCode.FAST_DISCHARGE, {"soc": round(s.min_soc)}), False

    def _stop_grid_charge(self, now: float) -> None:
        if self._grid_charging:
            self._grid_charging = False
            self._grid_charge_stopped = now

    def _forecast(self, now: float, primary: SetView, usable: Sequence[SetView], blocked: bool) -> tuple[int, Reason]:
        """Carry out the planner's action for now (SPEC-planner §7).

        L: charge from the grid at full power; starts only after 2 minutes without grid charging,
        stops at max_SOC (then as H) or 10 s after the plan stopped saying L. H: zero on the meter
        without delivering (charging from solar surplus stays). N: zero on the meter. X: deliver at
        full power, only after 2 minutes without grid charging and above min_SOC.
        """
        r = primary.report
        assert r is not None
        plan = self._plan
        if plan is PlanAction.CHARGE:
            self._plan_l_seen = now
        elif self._grid_charging and now - self._plan_l_seen < PLAN_CHARGE_GRACE:
            plan = PlanAction.CHARGE
        else:
            self._stop_grid_charge(now)
        charge, deliver, _ = self._group_limits(primary, blocked)
        if plan is PlanAction.CHARGE:
            if self._exporting:
                self._export_stopped, self._exporting = now, False  # scan #15: straight from X
            if self._all_full(primary) or charge <= 0:
                self._price_block = Reason(ReasonCode.PLAN_HOLD)  # full: as H
                return self._zero_meter(now, primary, usable, True)
            last_stop = max(self._grid_charge_stopped, self._export_stopped)
            if not self._grid_charging and now - last_stop < PLAN_RESTART_PAUSE:
                self._price_block = Reason(ReasonCode.PLAN_CHARGE_WAIT)
                return self._zero_meter(now, primary, usable, True)
            self._grid_charging = True
            self.controller.reset(now)
            power = int(charge) // 10 * 10
            return power, Reason(ReasonCode.PLAN_CHARGE, {"power": power})
        if plan is PlanAction.EXPORT:
            ready = self._exporting or now - self._grid_charge_stopped >= PLAN_RESTART_PAUSE
            if ready and deliver > 0 and not self._all_empty(primary):
                self._exporting = True
                self.controller.reset(now)
                power = int(deliver) // 10 * 10
                return -power, Reason(ReasonCode.PLAN_EXPORT, {"power": power})
        if plan is PlanAction.HOLD:
            return self._zero_meter(now, primary, usable, True)
        if plan is PlanAction.HOLD_EXPORT:
            return self._zero_meter(now, primary, usable, True, solar_to_grid=True)
        return self._zero_meter(now, primary, usable, blocked)

    def _zero_meter(
        self, now: float, primary: SetView, usable: Sequence[SetView], blocked: bool, solar_to_grid: bool = False
    ) -> tuple[int, Reason]:
        s = self.settings
        r = primary.report
        assert r is not None and self._p1_value is not None
        charge, deliver, why = self._group_limits(primary, blocked)
        if solar_to_grid:
            charge = 0.0  # H0: the plan exports the surplus (scan #8)

        # Below the minimum (self-consumption in standby): recharge gently, up to the minimum.
        # Scan #14: with several sets only the sets below the minimum, each with the recharge power.
        self._recharge = {}
        low = [v for v in (self._group or [primary]) if v.report is not None and v.report.soc < s.min_soc]
        if low and charge > 0:
            for v in low:
                own, _, _ = self._limits(v, blocked)
                self._recharge[v.key] = int(min(s.recharge_below_min_power, own)) // 10 * 10
            power = int(min(sum(self._recharge.values()), charge)) // 10 * 10
            self.controller.reset(now)
            return power, Reason(ReasonCode.RECHARGE_MIN, {"power": power})

        battery = sum(v.report.ac_exchange for v in usable if v.report is not None)
        self._battery_last = battery
        # B41: the part of the excluded load the battery would deliver for stays on the grid. It is
        # already out of the filtered P1 (lined up with it): ``grid`` is without it.
        self._aligned = self.aligner.update(now, self._excluded_load, self._p1_value - battery)
        grid = self._controller_grid(now, battery)
        excluded = exclusion_for_controller(self._aligned, self._p1_value, battery)
        self._excluded_now = excluded
        if self._p1_value > 0 and grid < 0 and excluded > 0 and self.aligner.at_edge(now):
            # §3: a "surplus" made by the exclusion alone (the meter takes the P1 in) is none.
            grid = 0.0
        pulsing = self._pulsing(now, battery, deliver, solar_to_grid)
        if pulsing is not None:
            return pulsing
        out = self.controller.step(
            ControllerInput(
                now=now,
                grid_power=grid,
                battery_power=battery,
                max_charge=charge,
                max_deliver=deliver,
                p1_interval=self._p1_interval or 1.0,
                sample=self._p1_seq,
                no_export=bool(self._export_blocked),
            )
        )
        sp = out.setpoint
        if sp < 0:
            params: dict[str, Any] = {"power": -sp, "grid": round(self._p1_value)}
            if excluded > 0:
                params["excluded"] = round(excluded)
            self._delivered_at = now
            return sp, Reason(ReasonCode.DELIVERING, params)
        if sp > 0:
            return sp, Reason(ReasonCode.CHARGING_SOLAR, {"power": sp})
        if out.waiting_for_direction:
            # The house used more than min_power all along: no surplus to charge from, so a swing
            # towards charging is the delivering set lagging behind a load; stay awake instead.
            awake = self._keep_awake(now, deliver, blocked, solar_to_grid)
            return awake if awake is not None else (0, Reason(ReasonCode.SWITCHING))
        if out.demand < 0 and deliver <= 0:
            if blocked:
                return 0, self._price_block or Reason(ReasonCode.BLOCKED)
            if self._all_empty(primary):
                return 0, Reason(ReasonCode.EMPTY, {"soc": round(r.soc)})
            return 0, why or Reason(ReasonCode.BLOCKED)
        if out.demand > 0 and solar_to_grid:
            return 0, Reason(ReasonCode.PLAN_HOLD_EXPORT)
        if out.demand > 0 and charge <= 0:
            if self._all_full(primary):
                return 0, Reason(ReasonCode.FULL, {"soc": round(r.soc)})
            if why is not None:
                return 0, why
        if out.demand > 0 and self.controller.solar_waiting is not None:
            # A surplus that is too small or not lasting yet (§1.2.1): say so, under H too.
            return 0, Reason(ReasonCode.CHARGING_SOLAR_SKIPPED, {"surplus": round(self.controller.solar_waiting)})
        if blocked and self._price_block is not None:
            # Idle under H (or a price block): say why the plan holds, also while the controller
            # waits for the set to reach 0 W. Before, the reason flipped each second between
            # plan_hold and idle_small right after a charge block (29-11 07:00).
            return 0, self._price_block
        awake = self._keep_awake(now, deliver, blocked, solar_to_grid)
        if awake is not None:
            return awake
        return 0, Reason(ReasonCode.IDLE_SMALL, {"power": round(abs(out.demand))})

    def _keep_awake(self, now: float, deliver: float, blocked: bool, solar_to_grid: bool) -> tuple[int, Reason] | None:
        """OPDRACHT-SPOED-live-800plus-starts §2: the controller would stop (demand dipped), but the
        house used at least ``min_power`` + 50 W all of the last minute and the battery delivered
        recently. 0 W puts an 800 Plus in standby within ~5 s, and a cold start takes > 15 s: hold
        ``min_power`` instead. That never goes into the grid: the house takes more all the time."""
        s = self.settings
        if blocked or solar_to_grid or deliver < s.min_power or self._delivered_at is None:
            return None
        if now - self._delivered_at > KEEP_AWAKE_AFTER or len(self._house) < 3:
            return None
        if now - self._house[0][0] < KEEP_AWAKE_WINDOW * 0.75:
            return None  # not enough of the last minute seen
        house = min(h for _, h in self._house)
        if house < s.min_power + KEEP_AWAKE_MARGIN:
            return None
        power = int(s.min_power)
        self.controller.hold(-power, now)
        return -power, Reason(ReasonCode.KEEP_AWAKE, {"power": power, "house": round(house)})

    def _pulsing(self, now: float, battery: float, deliver: float, solar_to_grid: bool) -> tuple[int, Reason] | None:
        """§3.3: while a pulsing load runs, hold the base load (no following, no step filter)."""
        assert self._p1_value is not None
        detector = self.pulsing
        if self._p1_seq != self._pulse_seq:
            self._pulse_seq = self._p1_seq
            detector.update(now, self._p1_value - battery, self.day_of(now))
            if self._twins is not None and self._p1_measured is not None and self._real_battery is not None and self._pulse_at is not None:
                # Battery into the grid = min(export, delivering), for the real set and for the twin.
                current = min(max(-self._p1_measured, 0.0), max(-self._real_battery, 0.0))
                zephyr = min(max(-self._p1_value, 0.0), max(-battery, 0.0))
                detector.count_export(now - self._pulse_at, current, zephyr)
            self._pulse_at = now
            self._house.append((now, self._p1_value - battery))
            while self._house and now - self._house[0][0] > KEEP_AWAKE_WINDOW:
                self._house.popleft()
        self.grid_filter.step_enabled = self.p1_profile.step_filter and not detector.active
        if not detector.active or deliver <= 0 or solar_to_grid:
            return None
        s = self.settings
        want = min(max(0.0, detector.base_w - s.target_grid_deliver), deliver)
        target = -int(round(want / 10) * 10) if want >= s.min_power else 0
        if abs(self.controller.setpoint - target) > s.deadband:
            self.controller.hold(target, now)
        power = -self.controller.setpoint
        params = {"period": round(detector.period_s), "low": round(detector.base_w), "high": round(detector.high_w), "power": power}
        return self.controller.setpoint, Reason(ReasonCode.PULSING_LOAD, params)

    def _room(self, v: SetView) -> dict[str, float | None]:
        """kWh until the set's max and min SOC (the stricter of ZEPHYR's and the set's own)."""
        r = v.report
        if r is None or not v.capacity_kwh:
            return {"room_charge_kwh": None, "room_deliver_kwh": None}
        s = self.settings
        floor = max(x for x in (s.min_soc, v.own_min_soc, r.min_soc, 0.0) if x is not None)
        ceil = min(x for x in (s.max_soc, r.max_soc, 100.0) if x is not None)
        return {
            "room_charge_kwh": max(0.0, ceil - r.soc) / 100 * v.capacity_kwh,
            "room_deliver_kwh": max(0.0, r.soc - floor) / 100 * v.capacity_kwh,
        }

    def _distribute(self, now: float, total: int, group: Sequence[SetView], reason: Reason, blocked: bool) -> dict[str, int]:
        """Share ``total`` over the sets: in shadow mode the twins follow their own setpoint (M7b),
        live the sets get it with their measured power as input (M7c)."""
        views: list[DistSet] = []
        circuits = fuse_groups(group, self.settings.group_fuse, self.settings.fuse_margin) if len(group) > 1 else []
        in_group = {k for g in circuits for k in g.keys}
        charges: dict[str, float] = {}
        delivers: dict[str, float] = {}
        for v in group:
            if v.key in in_group and v.report is not None:
                c, d, _ = self._limits(v, blocked)
                charges[v.key] = max(0.0, c - max(v.report.solar_power, 0.0))  # AC from the grid
                delivers[v.key] = d
        group_charge = within_groups(charges, circuits)
        group_deliver = within_groups(delivers, circuits)
        for v in group:
            r = v.report
            assert r is not None
            charge, deliver, _ = self._limits(v, blocked)
            if v.key in self._set_caps:
                charge = min(charge, self._set_caps[v.key])  # §7.3: the share of its phase's cap
            if v.key in group_charge:
                # OPDRACHT-groepszekering-per-fase: its share of its circuit.
                charge = min(charge, group_charge[v.key] + max(r.solar_power, 0.0))
                deliver = min(deliver, group_deliver[v.key])
            views.append(
                DistSet(
                    key=v.key,
                    number=v.number,
                    soc=r.soc,
                    capacity_kwh=v.capacity_kwh,
                    max_charge=charge,
                    max_deliver=deliver,
                    power=r.ac_exchange,
                    pv=r.solar_power,
                    standby=self._sets.get(v.key, _SetState()).standby,
                    startup_s=startup_time(r.product),
                    cold_startup_s=cold_startup_time(r.product),
                    eta_charge=v.eta_charge,
                    eta_deliver=v.eta_deliver,
                    **self._room(v),
                )
            )
        if self.mode in (Mode.FAST_CHARGE, Mode.FAST_DISCHARGE):
            how = FAST
        elif reason.code in DELIBERATE_CHARGE or reason.code is ReasonCode.PLAN_EXPORT:
            how = PLANNED
        else:
            how = NORMAL
        shadow = self._twins is not None
        cap = self._group_cap() if len(group) <= 1 else None
        if circuits:
            direction = 1 if total > 0 else -1
            loose = sum(d.max_charge if direction > 0 else d.max_deliver for d in views if d.key not in in_group)
            cap = loose + sum((group_charge if direction > 0 else group_deliver).values())
        result = self.distributor.step(now, total, views, how, real=self._real_power if shadow else None, follow=shadow, cap=cap)
        reports = {v.key: self._real_reports.get(v.key, v.report) for v in group} if shadow else {v.key: v.report for v in group}
        for key in result.adopted:
            # Taken over as it runs: no start, no command for what it already does (SPEC §7.2).
            state = self._sets.setdefault(key, _SetState(adopt=self._adopt_new))
            state.last_power = result.setpoints.get(key, 0)
            state.last_sent_at = now
            state.standby = False
            adopted = result.setpoints.get(key, 0)
            state.relay_state = (adopted > 0) - (adopted < 0)  # taken over as it runs: no own switch
            r = reports.get(key)
            if r is not None and r.ac_mode is not None:
                state.last_ac_mode = r.ac_mode
            if self._twins is not None and key in self._twins:
                # The twin runs at ZEPHYR's own share at once (no start-up), not at the other system's power.
                self._twins[key].adopt(now, float(result.setpoints.get(key, 0)))
        if shadow and (result.adopted or (self.distributor.takeover is not None and self.distributor.takeover["at"] == now)):
            for v in group:
                r = v.report  # in shadow mode the twin: what ZEPHYR's own picture of the set is
                if v.key in result.adopted or r is None:
                    continue
                if r.input_limit == 0 and r.output_limit == 0 and abs(r.battery_power_ac) < 50:
                    # Already idle: no standby command for a set that is standing still.
                    state = self._sets.setdefault(v.key, _SetState(adopt=self._adopt_new))
                    state.standby, state.last_power, state.zero_since = True, 0, now
                    state.relay_state = 0
        return result.setpoints

    def _adopt(self, state: _SetState, view: SetView, now: float) -> None:
        """OPDRACHT-herstart-standby §1: going live, continue from what the set reports.

        In standby: ZEPHYR is in standby too, the standby time already past, so a plan that holds
        sends nothing (before: a 0 W command woke the set, 5 min later standby again: one flash per
        restart). Standing still in smartMode 1: no command now, the normal standby timer runs.
        Running: the controller takes the power over (``take_over``)."""
        r = view.report
        assert r is not None
        state.adopt = False
        kind = adopted_state(r)
        self.adopted[view.key] = kind
        if kind == "active":
            return
        state.last_power, state.last_sent_at, state.relay_state = 0, now, 0
        if kind == "standby":
            state.standby = True
            state.zero_since = now - self.settings.standby_after
        else:
            state.zero_since = now

    def distributor_view(self, now: float) -> dict[str, Any] | None:
        """Diagnostics of the distributor (more than one set: shadow mode or live, M7c §11)."""
        if self._twins is None and self._group is None:
            return None
        return self.distributor.diagnostics(now)

    def _commands(self, now: float, sets: Sequence[SetView], targets: dict[str, int], all_standby: bool) -> list[Command]:
        commands: list[Command] = []
        for view in sets:
            state = self._sets.setdefault(view.key, _SetState(adopt=self._adopt_new))
            r = view.report
            if r is None or not view.online:
                continue
            if state.adopt:
                self._adopt(state, view, now)  # §1.2.3: the first report after going live
            sent = len(commands)
            self._commands_for(now, view, state, r, targets, all_standby, commands)
            if view.key in self.adopted and view.key not in self.first_commands and len(commands) > sent:
                self.first_commands[view.key] = commands[-1].kind
        self._grid_reverse(now, sets, commands)
        return commands

    def _commands_for(
        self,
        now: float,
        view: SetView,
        state: _SetState,
        r: SetReport,
        targets: dict[str, int],
        all_standby: bool,
        commands: list[Command],
    ) -> None:
        s = self.settings
        if r.calibrating or r.bypass:
            # The set calibrates itself or passes solar straight to the house: write nothing,
            # no 0 W and no standby (SPEC-basis §8). The idle timer starts again afterwards.
            state.zero_since = None
            return
        # First time we see the set (or settings changed): its SOC limits must match ours.
        flash_ok = state.counters.flash_count(now, 3600) < s.flash_limit_hour and state.counters.flash_count(now, 86400) < s.flash_limit_day
        state.flash_paused = not flash_ok
        if not state.limits_checked and flash_ok:
            state.limits_checked = True
            cause = (self.limits_cause or "soc_limits") if state.seen else "startup"
            state.seen = True
            if r.min_soc != s.min_soc or r.max_soc != s.max_soc:
                commands.append(Command(view.key, soc_limits_command(s.min_soc, s.max_soc), "soc_limits", cause))
                self._record(state, cause, now)
        target = targets.get(view.key, 0)
        # OPDRACHT-offgrid-stopcontact §7: no standby while the off-grid socket is on and feeds something.
        offgrid = r.grid_off_mode != 2 and r.offgrid_power > 5
        if target == 0:
            state.zero_since = state.zero_since if state.zero_since is not None else now
        else:
            state.zero_since = None
        go_standby = (all_standby or (state.zero_since is not None and now - state.zero_since >= s.standby_after)) and not offgrid
        if go_standby and not flash_ok:
            # Flash safety net (PLAN-M4b §2.7): 0 W in RAM instead of standby in flash.
            go_standby = False
            target = 0
        if go_standby:
            if not state.standby:
                commands.append(Command(view.key, standby_command(), "standby"))
                self._record(state, "standby", now)
                self._relay(state, r, 0, now, "standby")
                state.standby = True
                state.last_power = 0
                state.last_sent_at = now
            return
        if not self._should_send(state, target, now):
            return
        if target == state.last_power and _report_matches(r, target):
            # Refresh due, but the set already reports exactly this command: nothing to send.
            state.last_sent_at = now
            state.counters.record("skipped", now, self.day_of(now))
            return
        direction = AcMode.CHARGE if target > 0 else AcMode.DELIVER if target < 0 else None
        include_ac = direction is not None and (direction is not state.last_ac_mode or state.standby or r.ac_mode is not direction)
        commands.append(
            Command(
                view.key,
                power_command(target, include_ac_mode=include_ac, charge_max=r.charge_max_limit, deliver_max=r.inverse_max_power),
                "power",
            )
        )
        self._record(state, "power", now)
        self._relay(state, r, (target > 0) - (target < 0), now, "stop")
        if direction is not None:
            state.last_ac_mode = direction
        state.last_power = target
        state.last_sent_at = now
        state.standby = False

    def _relay(self, state: _SetState, r: SetReport, new: int, now: float, to_idle: str) -> None:
        """Count an own relay switch (OPDRACHT-zonneladen §3): every command that takes the set
        from idle to charging or delivering, back to idle (``to_idle``: stop or standby), or from
        one direction to the other. Before the first command the set's own report is the start."""
        old = state.relay_state
        if old is None:
            power = r.ac_exchange
            old = 1 if power > 50 else -1 if power < -50 else 0
        state.relay_state = new
        if new == old:
            return
        cause = "start" if old == 0 else to_idle if new == 0 else "direction"
        state.counters.record(f"relay_commanded:{cause}", now, self.day_of(now))

    def _count_peak(self, now: float, held_w: float) -> None:
        """Integrate the part of the grid power the controller does not see (a held peak)."""
        if self._peak_at is not None:
            t, w = self._peak_at
            dt = now - t
            if 0 < dt <= self.settings.step_hold + 5 and w > 0:
                self.peak_kwh += w / 1000 * dt / 3600
        self._peak_at = (now, max(held_w, 0.0))

    def _grid_reverse(self, now: float, sets: Sequence[SetView], commands: list[Command]) -> None:
        """Keep ``gridReverse`` of every set as wanted; rides along with a command of this step.

        Firmware 2.1.0 (API version 4) reports 0 (MEET-report v2.1.0, likely "not set"): export
        is not blocked there, so 0 counts as allowed and is only written over to block. A write
        the set does not take is tried ``GRID_REVERSE_TRIES`` times, then again after
        ``GRID_REVERSE_PAUSE`` (no write a minute on a set that keeps its own value).
        """
        if self._export_blocked is None:
            return
        wanted = GridReverse.BLOCKED if self._export_blocked else GridReverse.ALLOWED
        for view in sets:
            r = view.report
            state = self._sets.get(view.key)
            if r is None or not view.online or state is None or state.flash_paused or r.calibrating or r.bypass:
                continue
            if r.grid_reverse is None or r.grid_reverse is wanted:
                state.grid_reverse_tries = 0
                continue
            if wanted is GridReverse.ALLOWED and r.grid_reverse is GridReverse.OFF:
                state.grid_reverse_tries = 0
                continue  # not blocked: nothing to write
            if now < state.grid_reverse_paused_until:
                continue
            sent = state.grid_reverse_sent
            if sent is not None and sent[0] is wanted and now - sent[1] < 60:
                continue  # sent, the set has not reported it yet
            if sent is not None and sent[0] is wanted:
                state.grid_reverse_tries += 1
                if state.grid_reverse_tries >= GRID_REVERSE_TRIES:
                    state.grid_reverse_paused_until = now + GRID_REVERSE_PAUSE
                    state.grid_reverse_tries = 0
                    state.grid_reverse_sent = None
                    self.grid_reverse_not_taken[view.key] = {"wanted": int(wanted), "reported": int(r.grid_reverse), "at": now}
                    continue
            props = grid_reverse_command(wanted is GridReverse.ALLOWED)
            for index, command in enumerate(commands):
                if command.key == view.key:
                    commands[index] = replace(command, props={**command.props, **props})
                    break
            else:
                commands.append(Command(view.key, props, "grid_reverse"))
            state.grid_reverse_sent = (wanted, now)
            self._record(state, "grid_reverse", now)

    def _should_send(self, state: _SetState, target: int, now: float) -> bool:
        """Write rules (SPEC-meerdere-sets §2.3)."""
        last = state.last_power
        if last is None:
            return True
        since = now - state.last_sent_at
        if target == last:
            return since >= 60 and not state.standby  # refresh
        if target == 0 or last == 0 or (target > 0) != (last > 0):
            return target == 0 or since >= 2
        if since < 2:
            return False
        # A small change is meter noise more often than a real one (seen in shadow mode:
        # -180, -170, -180, -190 W within 10 s). It waits for the refresh.
        return abs(target - last) >= self.settings.min_command_step or since >= 60

    def _controller_grid(self, now: float, battery: float = 0.0) -> float:
        """P1 for the controller: filtered (short peaks held back, small noise smoothed).

        The step filter only applies while delivering or idle. While the battery charges,
        a rise (a load switching on, or a cloud over the panels) must lower the charging at
        once; holding it would charge the battery from the grid for up to ``step_hold``
        seconds (seen live: +2.2 kW import while the charge setpoint went up).

        The same holds just after the charging stopped: the rise then comes partly from ZEPHYR
        itself (the set no longer takes the surplus). Holding it made the controller see "idle"
        and restart ``switch_delay`` (simulation: delivering after 21 s instead of 10 s). A short
        peak is still not delivered for, because swapping direction waits ``switch_delay``.
        """
        filtered = self.grid_filter.value(now)
        assert self._p1_value is not None
        charging_side = battery > 0 or self.controller.charging_side
        raw = self._p1_value - self._aligned
        value = raw if filtered is None or (charging_side and self.grid_filter.holding) else filtered
        self._count_peak(now, raw - value)
        if not self._align_p1:
            return value
        # Live: the grid as it was when the set's report was made (see ``set_live``).
        self._grid_history.append((now, value))
        at = now - self.settings.twin_delay
        aligned = self._grid_history[0][1]
        for t, v in self._grid_history:
            if t <= at:
                aligned = v
            else:
                break
        return aligned

    @property
    def p1_now(self) -> float | None:
        """Latest grid power as measured by the P1 (W, + import): unfiltered, without the twin."""
        return self._p1_measured

    @property
    def excluded_raw(self) -> float:
        """The excluded meter(s) as given (W), before lining up with the P1."""
        return self._excluded_load

    @property
    def excluded_now(self) -> float:
        """W of the excluded load (B41) the battery did not deliver for in the last step."""
        return self._excluded_now

    def _record(self, state: _SetState, kind: str, now: float) -> None:
        if self.count_commands:
            state.counters.record(kind, now, self.day_of(now))

    def p1_profile_view(self, now: float) -> dict[str, Any]:
        """The P1 profile and the times that follow from the meter interval (diagnostics)."""
        s = self.settings
        meter = self._p1_interval or 0.0
        while self._stale_events and now - self._stale_events[0] > 86_400:
            self._stale_events.popleft()
        profile = self.p1_profile
        return {
            "interval_s": None if self._p1_interval is None else round(self._p1_interval, 2),
            "samples": len(self._p1_gaps),
            "profile": profile.profile if profile.decided else None,
            "since_s": None if profile.changed_at is None else round(now - profile.changed_at),
            "step_filter": profile.step_filter,
            "stale_after_s": round(max(s.p1_stale_after, 3 * meter), 1) if self._p1_interval is not None else s.p1_lost_after,
            "lost_after_s": round(max(s.p1_lost_after, 6 * meter), 1),
            "deviation_time_s": round(max(s.deviation_time, 2 * meter), 1),
            "slow_control": meter > s.slow_p1_interval,
            "stale_24h": len(self._stale_events),
            **self._probe_counts(now),
        }

    def _probe_counts(self, now: float) -> dict[str, Any]:
        while self._probes and now - self._probes[0][0] > 86_400:
            self._probes.popleft()
        alive = sum(1 for _, r in self._probes if r == "alive")
        return {
            "p1_probe_24h": {"alive": alive, "stale": sum(1 for _, r in self._probes if r == "stale")},
            # §2.3: the sensor reports a change only (the meter answered a probe often).
            "reports_on_change_only": alive >= PROBES_FOR_NOTICE,
        }

    def abort_probe(self) -> None:
        """§2.5: a probe running at a reload or restart is dropped, without a result."""
        self._probe = None

    def probes_export(self, now: float, wall: float) -> list[list[Any]]:
        return [[round(wall - (now - t), 1), r] for t, r in self._probes if now - t <= 86_400]

    def probes_restore(self, stored: Iterable[Any], now: float, wall: float) -> None:
        for item in stored:
            if isinstance(item, list | tuple) and len(item) == 2 and item[1] in ("alive", "stale"):
                t = now - (wall - float(item[0]))
                if now - t <= 86_400:
                    self._probes.append((t, str(item[1])))

    def counters_record(self, key: str, kind: str, now: float) -> None:
        """Count a write made outside the engine (live writes, the write test)."""
        self._sets.setdefault(key, _SetState(adopt=self._adopt_new)).counters.record(kind, now, self.day_of(now))

    def counters_export(self, now: float, wall: float) -> dict[str, Any]:
        """The counters of every set, to keep over a restart (wall-clock seconds)."""
        return {key: state.counters.as_dict(now, wall) for key, state in self._sets.items()}

    def stale_export(self, now: float, wall: float) -> list[float]:
        """The P1 stale events of the last 24 h as wall-clock seconds (kept over a restart)."""
        return [round(wall - (now - t), 1) for t in self._stale_events if now - t <= 86_400]

    def stale_restore(self, stored: Iterable[float], now: float, wall: float) -> None:
        for at in stored:
            t = now - (wall - float(at))
            if now - t <= 86_400:
                self._stale_events.append(t)

    def counters_restore(self, data: Mapping[str, Any] | None, now: float, wall: float) -> None:
        for key, stored in (data or {}).items():
            if isinstance(stored, Mapping) and not str(key).startswith("_"):
                self._sets.setdefault(key, _SetState(adopt=self._adopt_new)).counters.restore(stored, now, wall)

    def pack_timelines(self, now: float, wall: float) -> dict[str, list[dict[str, Any]]]:
        """OPDRACHT-packstate-flapperen-vol §1: the last packState changes per set, for the diagnostics."""
        return {key: state.counters.timeline_view(now, wall) for key, state in self._sets.items()}

    def counters(self, now: float) -> dict[str, dict[str, int]]:
        """Writes and relay switches per set over the last hour and 24 hours (B33)."""
        return {key: state.counters.snapshot(now) | {"flash_paused": int(state.flash_paused)} for key, state in self._sets.items()}

    @staticmethod
    def _action(total: int, reason: Reason) -> Action:
        if total > 0:
            return Action.CHARGE
        if total < 0:
            return Action.DELIVER
        if reason.code in (ReasonCode.STANDBY_MODE, ReasonCode.P1_LOST, ReasonCode.P1_MISSING):
            return Action.STANDBY
        if reason.code is ReasonCode.CALIBRATING:
            return Action.CALIBRATION
        if reason.code in (ReasonCode.BLOCKED, ReasonCode.TEMPERATURE, ReasonCode.NO_SET, ReasonCode.P1_STALE, ReasonCode.P1_TOO_SLOW):
            return Action.BLOCKED
        return Action.HOLD


REFRESH_TOLERANCE = 10
"""W: a reported limit this close to the command counts as the same. ZEPHYR rounds to 10 W;
another system (shadow mode) writes exact values such as 296 W, which otherwise caused a
refresh every minute (seen at a tester: ~60 of 68 writes per hour)."""


def _report_matches(report: SetReport, target: int) -> bool:
    """True when the set reports the power command ZEPHYR would refresh (within 10 W)."""
    if report.smart_mode != 1:
        return False
    if target > 0:
        sent = min(target, report.charge_max_limit) if report.charge_max_limit else target
        return report.ac_mode is AcMode.CHARGE and abs(report.input_limit - sent) < REFRESH_TOLERANCE and report.output_limit == 0
    if target < 0:
        sent = min(-target, report.inverse_max_power) if report.inverse_max_power else -target
        return report.ac_mode is AcMode.DELIVER and abs(report.output_limit - sent) < REFRESH_TOLERANCE and report.input_limit == 0
    return report.input_limit == 0 and report.output_limit == 0
