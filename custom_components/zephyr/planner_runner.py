"""The planner in Home Assistant (SPEC-planner §2, §4, §5), shadow first.

Collects the inputs (Nord Pool prices with the tariffs, Solcast, the learned
consumption, the battery), runs the planner and keeps the outcome for the
entities and the diagnostics. In this version the plan is only calculated and
shown; the mode *Dynamic Forecasting* that carries it out follows.

* Recalculated every quarter at :10 s, when the prices change (tomorrow known),
  after a restart and, while there is no price for now, every minute (§5).
* Consumption is learned per hour from the cost log (house = import − export +
  solar − charged + delivered), in ZEPHYR's own storage (§2.3).
* The cost log gets the plan's action and expected cost per quarter (B38).
"""

from __future__ import annotations

import asyncio
import dataclasses
import time
from collections import deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import is_up
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CALIBRATION_DAYS,
    CONF_CURTAIL_MODE,
    CONF_EXCLUDED_AIRCOS,
    CONF_EXCLUDED_CLIMATE,
    CONF_EXCLUDED_ENERGY,
    CONF_EXCLUDED_MODES,
    CONF_PLAN_ALLOW_EXPORT,
    CONF_PLAN_BUFFER,
    CONF_PLAN_BUFFER_RELEASE,
    CONF_PLAN_CHARGE_START_COST,
    CONF_PLAN_GRID_CHARGE_COST,
    CONF_PLAN_LOAD_MARGIN,
    CONF_PLAN_WEAR_COST,
    CONF_PRICE_ENTITY,
    CONF_WORKDAY_ENTITY,
    CURTAIL_OFF,
    DEFAULT_EXCLUDED_MODES,
    DEFAULT_PLAN_BUFFER_RELEASE,
    DEFAULT_PLAN_CHARGE_START_COST,
    DEFAULT_PLAN_GRID_CHARGE_COST,
    DEFAULT_PLAN_WEAR_COST,
    DOMAIN,
    LOGGER,
)
from .core.aircos import aircos_from_options, meter_groups, not_from_battery
from .core.calibration import DEFAULT_INTERVAL_DAYS, REST_MAX, Calibration
from .core.energy_counters import band_etas
from .core.engine import Mode
from .core.forecast_plan import (
    DEFAULT_LOAD_KWH_PER_HOUR,
    QUARTER,
    BatteryInput,
    HorizonSlot,
    PlanOutcome,
    PlanState,
    build_horizon,
    grid_limits_for,
    horizon_markets,
    make_plan,
    market_slots,
    merge_reserve,
    no_prices,
    plan_appliances,
    price_at,
    quarter_floor,
    reason,
    remember,
    slot_cost,
    solar_per_quarter,
    with_appliances,
)
from .core.load_profile import WEEKEND, WORKDAY, HourEnergy, LoadProfile, blocked_share, day_type_of, profile_from_history
from .core.plan_check import expectations, record_fields
from .core.plan_execution import IDLE_KWH, stronger
from .core.plan_view import local_midnight, plan_view
from .core.plan_why import explain, room_days
from .core.planner import Action, PlannerSettings
from .core.price_forecast import MODE_USE
from .core.price_window import PriceSlot
from .core.tariff_table import billed_market
from .core.vacation import base_load
from .curtail import planner_curtails
from .prices import price_state
from .solar_recorder import solar_entities

if TYPE_CHECKING:
    from . import ZephyrRuntime

STORAGE_VERSION = 1
SNAPSHOT_EVERY = timedelta(minutes=15)
SNAPSHOTS = 120
"""≥ 24 hours of snapshots every 15 minutes (§4)."""
FIRST_RUN_DELAY = 5.0
"""s after startup, so the sets have reported."""
LEARN_FROM_DAYS = 28
"""First fill of the profile: this many days of the recorder's hourly statistics, else of the cost log."""
FILL_BELOW_HOURS = 48
MIN_VACATION_COUNT = 1
"""Hours of vacation use per day type and hour before the planner trusts them over the standby use."""
"""Fill from the recorder while fewer hours than this have been learned."""
MIN_FILL_HOURS = 24
"""A fill from the recorder replaces the profile only with at least this many hours."""
FILL_RETRY = timedelta(hours=24)
"""OPDRACHT-snelle-opstart §2: with the same inputs a fill is tried again only after this long."""
PLUG_HISTORY_WAIT = 900.0
"""s the background fill waits for the plugs' recorder history before it fills once more (§4)."""
ISSUE_PRICE_FORMAT = "price_format"
# HA's own Nord Pool answers its action only once it has loaded: at a restart the sensor has a
# value before ZEPHYR can read its prices. The repair waits until they stay unreadable this long.
PRICE_FORMAT_GRACE = timedelta(minutes=10)
ISSUE_BUFFER = "buffer_not_refilled"
ISSUE_PROFILE_LOW = "profile_too_low"
BUFFER_ALERT_AFTER = timedelta(minutes=30)
"""B37: the buffer stays short with no refill in the plan this long before the melding."""


def planner_settings(options: Mapping[str, Any]) -> PlannerSettings:
    return PlannerSettings(
        wear_cost=float(options.get(CONF_PLAN_WEAR_COST, DEFAULT_PLAN_WEAR_COST)),
        grid_charge_cost=float(options.get(CONF_PLAN_GRID_CHARGE_COST, DEFAULT_PLAN_GRID_CHARGE_COST)),
        charge_start_cost=float(options.get(CONF_PLAN_CHARGE_START_COST, DEFAULT_PLAN_CHARGE_START_COST)),
        allow_export=bool(options.get(CONF_PLAN_ALLOW_EXPORT, False)),
        load_margin=float(options.get(CONF_PLAN_LOAD_MARGIN, 0.0)) / 100,
        curtail=planner_curtails(options),
        buffer_release_hours=float(options.get(CONF_PLAN_BUFFER_RELEASE, DEFAULT_PLAN_BUFFER_RELEASE)),
    )


def day_type(local: datetime, workdays: Mapping[date, bool] | None = None) -> str:
    return day_type_of(local, workdays)


def house_kwh(record: Mapping[str, Any], solar_known: bool) -> float | None:
    """House consumption of a closed cost quarter; without a solar counter only when there is no solar at all."""
    value = record.get("house_kwh")
    if value is not None:
        return float(value)
    if solar_known:
        return None
    try:
        return float(record["import_kwh"]) - float(record["export_kwh"]) - float(record["charge_kwh"]) + float(record["discharge_kwh"])
    except (KeyError, TypeError, ValueError):
        return None


class PlanRunner:
    def __init__(self, hass: HomeAssistant, entry_id: str, options: Mapping[str, Any], runtime: ZephyrRuntime) -> None:
        self._markets_by_start: dict[datetime, float] = {}
        self.hass = hass
        self.entry_id = entry_id
        self.runtime = runtime
        self.profile_source = "none"
        self.price_entity: str | None = options.get(CONF_PRICE_ENTITY)
        self.settings = planner_settings(options)
        self.curtail_mode: str = options.get(CONF_CURTAIL_MODE, CURTAIL_OFF)
        self.buffer = float(options.get(CONF_PLAN_BUFFER, 0.0))
        self.buffer_alert: dict[str, Any] | None = None
        self.profile_low = False
        """§2.3.4: the warning *verbruiksprofiel lijkt te laag* is up."""
        """B37: the melding *buffer niet aangevuld* while it stands (diagnostics, panel)."""
        self._buffer_short_since: datetime | None = None
        self.calibration_days = float(options.get(CONF_CALIBRATION_DAYS, DEFAULT_INTERVAL_DAYS))
        self.calibration = Calibration(interval_days=self.calibration_days)
        from .price_forecast_source import PriceForecastSource

        self.price_forecast = PriceForecastSource(hass, entry_id, options)
        """Optional jeroen.nl forecast after the known prices (OPDRACHT-prijsvoorspelling-jeroen)."""
        # OPDRACHT-prijsverwachting: the real market prices and today's tax parts for its checks.
        self.price_forecast.actual = self._actual_market
        self.price_forecast.tax_parts = self._tax_parts
        self.profile = LoadProfile()
        self.aircos = not_from_battery(
            aircos_from_options(options, energy_key=CONF_EXCLUDED_ENERGY, climate_key=CONF_EXCLUDED_CLIMATE, list_key=CONF_EXCLUDED_AIRCOS)
        )
        """B41: the air conditioners the battery may not feed (OPDRACHT-meerdere-aircos)."""
        # Each counter once (a multi-split shares one, OPDRACHT-airco-gedeelde-meter §4). Order kept,
        # so only a list with a doubled counter changes (and the doubled profile is filled again).
        self.excluded_entity: str | None = ",".join(dict.fromkeys(a.energy_entity for a in self.aircos)) or None
        """Their energy counters (one: the counter itself, as before); a change fills the profile again."""
        self.excluded_climate: str | None = self.aircos[0].climate_entity if self.aircos else None
        self.excluded_modes: list[str] = list(options.get(CONF_EXCLUDED_MODES, DEFAULT_EXCLUDED_MODES))
        self.excluded_profile = LoadProfile()
        """That load's use per hour while excluded; the house profile is without it."""
        self.workday_entity: str | None = options.get(CONF_WORKDAY_ENTITY)
        self.workdays: dict[date, bool] = {}
        """Day → workday (True) or not, from the Workday integration (holidays count as weekend)."""
        self.vacation_profile = LoadProfile()
        """B42: use per hour while on vacation (kept apart from the normal profile)."""
        self.hour: dict[str, Any] = {}
        """The hour being collected for the profile: ``start`` (ISO local), ``kwh``, ``quarters``."""
        self.reserve: list[PriceSlot] = []
        """Saved prices (§2.1): used after midnight when the source has none for now yet."""
        self._format_bad_since: datetime | None = None  # prices unreadable since (PRICE_FORMAT_GRACE)
        self.outcome: PlanOutcome | None = None
        """Round-trip efficiency of the last plan (η_in × η_out), for the solar value check."""
        self.inputs: dict[str, Any] = {}
        self.snapshots: deque[dict[str, Any]] = deque(maxlen=SNAPSHOTS)
        self.known_at: dict[date, datetime] = {}
        """Day → when its prices were first seen (the panel shows "known since hh:mm")."""
        self.by_quarter: dict[str, tuple[str, float, float | None]] = {}
        """Per quarter the plan at its start: action, cost and expected SOC at its end (%)."""
        self.ahead: dict[str, dict[str, dict[str, float]]] = {}
        """Plan against reality: per local day (ISO date) the day-ahead plan's expectations per quarter (UTC ISO)."""
        """Quarter start (ISO UTC) → (action, expected cost) of the first plan in that quarter."""
        self._listeners: list[Callable[[], None]] = []
        self._task: asyncio.Task[None] | None = None
        self._appliance_inputs: tuple[Any, Any, Any, Any] | None = None
        self._again = False
        self._reason: str | None = None  # why the next run happens (plan_execution.CHANGE_REASONS)
        self.run_reason = "start"  # why the plan being calculated runs
        self._last_actions: dict[str, str] = {}  # quarter (UTC ISO) -> action of the last plan
        self.changed_by: dict[str, str] = {}  # quarter -> reason of the last run that changed its action
        self._last_snapshot: datetime | None = None
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.planner")
        self._loaded = False
        self._save_after_load = False
        self._fill_task: asyncio.Task[None] | None = None
        self._fill_reason: str | None = None
        self._fill_waits_for_plugs = False
        self.profile_fill: dict[str, Any] = {}
        """The last fill attempt (OPDRACHT-snelle-opstart §2, §5): when, hours, why none, inputs."""

    @property
    def enabled(self) -> bool:
        return bool(self.price_entity)

    # --- lifecycle --------------------------------------------------------------

    def apply_options(self, options: Mapping[str, Any]) -> None:
        """Planner settings changed without a reload (UI-7): plan again with them."""
        self.settings = planner_settings(options)
        self.curtail_mode = options.get(CONF_CURTAIL_MODE, CURTAIL_OFF)
        self.buffer = float(options.get(CONF_PLAN_BUFFER, 0.0))
        self.calibration_days = float(options.get(CONF_CALIBRATION_DAYS, DEFAULT_INTERVAL_DAYS))
        self.calibration.interval_days = self.calibration_days
        self.price_forecast.apply_options(options)
        self.async_request("settings")

    async def async_start(self) -> Callable[[], None]:
        stored = await self._store.async_load() or {}
        self._loaded = True
        await self.price_forecast.async_load()
        self.profile = LoadProfile.from_dict(stored.get("profile"))
        self.hour = dict(stored.get("hour") or {})
        self.reserve = _slots_from_store(stored.get("reserve"))
        self.profile_source = str(stored.get("profile_source") or ("stored" if self.profile.mean_count else "none"))
        self.excluded_profile = LoadProfile.from_dict(stored.get("excluded_profile"))
        self.vacation_profile = LoadProfile.from_dict(stored.get("vacation_profile"))
        self.calibration = Calibration.from_dict(stored.get("calibration"), self.calibration_days)
        new_count = self.calibration.last_full is None
        self._calibration_tick(dt_util.utcnow())
        if new_count or self._save_after_load:
            self._save(1)  # also the start of a new calibration count, not only with the next save
        self.ahead = {str(k): v for k, v in (stored.get("ahead") or {}).items() if isinstance(v, dict)}
        # B41: a profile learned with another (or no) excluded load mixes it in: fill again.
        changed = stored.get("profile", None) is not None and stored.get("excluded_entity") != self.excluded_entity
        plugs_changed = stored.get("profile", None) is not None and stored.get("appliance_plugs", []) != self._plugs()
        if plugs_changed:
            LOGGER.debug("Appliance plugs changed: consumption profile filled again without them")
        if changed:
            LOGGER.debug(
                "Excluded load changed (%s → %s): consumption profile filled again", stored.get("excluded_entity"), self.excluded_entity
            )
            self.excluded_profile = LoadProfile()
        self.profile_fill = dict(stored.get("profile_fill") or {})
        if (self.profile.mean_count < FILL_BELOW_HOURS or changed or plugs_changed) and not self._fill_tried_lately():
            # OPDRACHT-snelle-opstart §1: in the background; the planner runs on the stored (or
            # standard) profile until the fill is in, then plans again.
            self._fill_task = self.hass.async_create_background_task(self._fill_in_background(), "zephyr: consumption profile")
        assert self.price_entity is not None
        unsubs: list[Callable[[], None]] = [
            async_track_time_change(self.hass, self._on_minute, second=10),
            async_track_state_change_event(self.hass, [self.price_entity], self._on_price_change),
            *(
                [async_track_state_change_event(self.hass, [self.price_forecast.entity], self._on_forecast_change)]
                if self.price_forecast.entity
                else []
            ),
            async_call_later(self.hass, FIRST_RUN_DELAY, self._on_first),
            self.price_forecast.async_start(),  # DynTarNL: asked every hour when installed
        ]

        def stop() -> None:
            for unsub in unsubs:
                unsub()
            if self._task is not None and not self._task.done():
                self._task.cancel()
            if self._fill_task is not None and not self._fill_task.done():
                self._fill_task.cancel()
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_PRICE_FORMAT)

        return stop

    def _fill_inputs(self) -> dict[str, Any]:
        """What a fill from the recorder depends on: with the same inputs a failed fill fails again."""
        costs = self.runtime.costs
        return {
            "import": sorted(costs.import_counters) if costs is not None else [],
            "export": sorted(costs.export_counters) if costs is not None else [],
            "solar": sorted(costs.solar_entities) if costs is not None else [],
            "battery": self._battery_entity(),
            "aircos": sorted({a.energy_entity for a in self.aircos if a.energy_entity}),
            "plugs": self._plugs(),
            "excluded": self.excluded_entity,
        }

    def _fill_tried_lately(self) -> bool:
        """OPDRACHT-snelle-opstart §2: the same inputs were tried less than ``FILL_RETRY`` ago."""
        last = dt_util.parse_datetime(str(self.profile_fill.get("last") or ""))
        if last is None or self.profile_fill.get("inputs") != self._fill_inputs():
            return False
        if dt_util.utcnow() - last >= FILL_RETRY:
            return False
        LOGGER.debug("Consumption profile: tried at %s with the same inputs, next try after %s", last, last + FILL_RETRY)
        return True

    async def _fill_in_background(self) -> None:
        """The fill at startup, without holding up the setup (OPDRACHT-snelle-opstart §1, §4)."""
        try:
            await self._fill_profile()
            self.async_request()
            appliances = self.runtime.appliances
            if self._fill_waits_for_plugs and appliances is not None:
                # The runs of a new plug came in later: once more, so they leave the house profile.
                await appliances.async_history_ready(timeout=PLUG_HISTORY_WAIT)
                if not appliances.history_pending:
                    await self._fill_profile()
                    self.async_request()
        except asyncio.CancelledError:
            raise
        except Exception:
            LOGGER.exception("Consumption profile fill failed")

    async def _fill_profile(self) -> None:
        """First fill (§2.3): the recorder, else the cost log if the profile is still empty."""
        self._fill_reason = None
        try:
            filled = await self._learn_from_recorder()
        except Exception:  # the recorder is a nice-to-have: never block the planner
            LOGGER.exception("Consumption profile from the recorder failed")
            filled, self._fill_reason = 0, "error"
        # The cost log before B41 has no use of the excluded load: with a changed load the
        # old profile stays until the recorder (or the live hours) give a better one.
        if filled < MIN_FILL_HOURS and self.profile.mean_count == 0:
            await self._learn_from_history()
        self.profile_fill = {
            "last": dt_util.utcnow().isoformat(),
            "hours": filled,
            "reason": self._fill_reason,
            "inputs": self._fill_inputs(),
        }
        self._save(10)

    async def async_reset_profile(self, refill: bool = True) -> dict[str, Any]:
        """Action ``zephyr.reset_profile`` (PT9): forget the learned consumption, optionally fill it again."""
        self.profile, self.excluded_profile, self.hour = LoadProfile(), LoadProfile(), {}
        self.profile_source = "none"
        if refill:
            await self._fill_profile()
        else:
            self._save(1)
        LOGGER.info("Consumption profile reset (%s, %s hours)", self.profile_source, self.profile.mean_count)
        self.async_request("settings")
        return {"profile_source": self.profile_source, "hours": self.profile.mean_count}

    def plan_response(self) -> dict[str, Any]:
        """Action ``zephyr.get_plan``: the current plan for automations (blocks, quarters, figures)."""
        outcome = self.outcome
        if outcome is None:
            return {"state": None, "calculated_at": None, "blocks": [], "timeline": []}
        return {
            "state": str(outcome.state),
            "calculated_at": outcome.calculated_at.isoformat(),
            "summary": outcome.summary(),
            "blocks": [b.as_dict() for b in outcome.blocks],
            "why_notes": outcome.why_notes,
            "timeline": outcome.timeline(),
            # SPEC-zephyr-control Z2: where the flexible loads run (docs/API.md).
            "flexible": self.runtime.flexible.response() if self.runtime.flexible is not None else None,
            # OPDRACHT-zephyr-api-appliance-plan §1b: chosen start and costs of the planned runs.
            "appliances": self.runtime.appliances.plan_response() if self.runtime.appliances is not None else {"planned": []},
            # SPEC-zephyr-control Z5: what the loads of ZEPHYR Control reported last.
            "control": self.runtime.control_states.view() if getattr(self.runtime, "control_states", None) is not None else {},
        }

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _current(self) -> PlanOutcome | None:
        """The own plan; right after a reload the plan of the setup before, until the first own
        plan is there (at most 15 min). Otherwise L stopped after 10 s and paused 2 min (scan #11)."""
        if self.outcome is not None:
            return self.outcome
        control = self.runtime.control
        if control is None or control.inherited_plan is None or control.inherited_until is None:
            return None
        if dt_util.utcnow() >= control.inherited_until:
            return None
        inherited: PlanOutcome = control.inherited_plan
        return inherited

    def idle_at(self, moment: datetime) -> bool:
        """The plan's step for ``moment`` expects no energy from its action: N or X with an empty
        battery, L with a full one (the planner may pick them when they cost the same as H)."""
        outcome = self._current()
        if outcome is None or outcome.state == PlanState.NO_PRICES:
            return False
        for slot, action, step in zip(outcome.slots, outcome.plan.actions, outcome.plan.steps, strict=False):
            if slot.start <= moment < slot.start + QUARTER:
                if action in (Action.DELIVER, Action.EXPORT):
                    return step.delivered < IDLE_KWH
                if action is Action.CHARGE:
                    return step.grid_charged < IDLE_KWH
                return False
        return False

    def action_at(self, moment: datetime) -> Action | None:
        """The plan's action for ``moment``: N without prices, None without a plan for that quarter."""
        outcome = self._current()
        if outcome is None:
            return None
        if outcome.state == PlanState.NO_PRICES:
            return Action.DELIVER
        for slot, action in zip(outcome.slots, outcome.plan.actions, strict=False):
            if slot.start <= moment < slot.start + QUARTER:
                return action
        return None

    # --- triggers (§5) -------------------------------------------------------------

    @callback
    def _on_forecast_change(self, _event: Any) -> None:
        self.async_request("forecast")

    @callback
    def _on_first(self, _now: datetime) -> None:
        self.async_request()

    @callback
    def _on_minute(self, now: datetime) -> None:
        self._calibration_tick(dt_util.as_utc(now))
        waiting = self.outcome is None or self.outcome.state in (PlanState.NO_PRICES, PlanState.PRICE_RESERVE)
        if waiting or dt_util.as_utc(now).minute % 15 == 0:
            self.async_request()

    @callback
    def _on_price_change(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if _price_key(old) != _price_key(new):
            self.async_request("prices")

    @callback
    def async_request(self, reason: str = "replan") -> None:
        """Recalculate now (once more after the running calculation if one is busy).

        ``reason`` says why (``plan_execution.CHANGE_REASONS``); kept for the quarters it changes."""
        self._reason = stronger(self._reason, reason)
        if self._task is not None and not self._task.done():
            self._again = True
            return
        self._task = self.hass.async_create_task(self._run(), "zephyr: plan")

    async def async_preview_appliance(self, runs: list[Any]) -> bool:
        """Place ``runs`` (not stored) on the last plan, with the planned runs as they are; the
        planned runs themselves are not touched. False: no plan yet to place them on."""
        appliances = self.runtime.appliances
        inputs = self._appliance_inputs
        if appliances is None or inputs is None:
            return False
        slots, battery, settings, prev_action = inputs
        existing = [dataclasses.replace(r, details=dict(r.details)) for r in appliances.planned]
        await self.hass.async_add_executor_job(
            plan_appliances, slots, battery, dt_util.utcnow(), settings, [*existing, *runs], appliances.planning_profiles(), prev_action
        )
        appliances.full_use(runs)
        return True

    async def async_wait(self) -> None:
        """Until the running (or just requested) calculation is done."""
        while self._task is not None and not self._task.done():
            await asyncio.shield(self._task)

    async def _run(self) -> None:
        while True:
            self._again = False
            self.run_reason, self._reason = self._reason or "replan", None
            try:
                await self.async_calculate()
            except Exception:
                LOGGER.exception("Planner failed")
            if not self._again:
                return

    # --- calculating ---------------------------------------------------------------

    def _battery(self) -> BatteryInput | None:
        totals = self.runtime.totals()
        control = self.runtime.control
        if totals.capacity_kwh is None or totals.soc is None or control is None or totals.sets_online == 0:
            return None
        settings = control.engine.settings
        charge_kw, deliver_kw = control.power_limits_kw()
        peak = control.engine.peak
        limits = grid_limits_for(
            settings.main_fuse,
            settings.fuse_margin,
            control.three_phases,
            settings.max_grid_import,
            peak_kw=peak.target_kw() if peak.enabled else None,
        )
        energy = self.runtime.energy
        counters = list(energy.counters.sets.values()) if energy is not None else []
        return BatteryInput(
            capacity_kwh=totals.capacity_kwh,
            soc=totals.soc,
            min_soc=settings.min_soc,
            max_soc=100.0 if self.calibration.active(dt_util.utcnow()) else settings.max_soc,
            charge_kw=charge_kw,
            deliver_kw=deliver_kw,
            buffer=self.buffer,
            grid_limits=limits,
            drain_kw=self.runtime.costs.self_use_w()[0] / 1000 if self.runtime.costs is not None else 0.0,
            eta_in_bands=band_etas(counters, "in"),
            eta_out_bands=band_etas(counters, "out"),
            sets=max(totals.sets_online, 1),
            # OPDRACHT-capaciteitstarief §4: a new monthly peak costs, and a reserve for peaks.
            peak_kw=peak.target_kw() if peak.enabled else None,
            peak_eur_per_kw=control.peak_tariff()["eur_per_kw_month"] if peak.enabled else 0.0,
            peak_reserve_kwh=control.peak_reserve_kwh(
                totals.capacity_kwh * max(settings.max_soc - settings.min_soc, 0.0) / 100, max(totals.sets_online, 1)
            )[0],
        )

    def _solar(self) -> tuple[Callable[[datetime], float], str]:
        solar = self.runtime.solar
        forecast = solar_per_quarter(solar.forecast_periods() if solar is not None else [])
        if forecast:
            return lambda t: forecast.get(t, 0.0), "forecast"
        if solar is not None and solar.energy_entities:
            yesterday: dict[date, dict[int, float]] = {}

            def from_yesterday(t: datetime) -> float:
                local = dt_util.as_local(t)
                day = local.date() - timedelta(days=1)
                if day not in yesterday:
                    yesterday[day] = solar.history.production_per_hour(day.isoformat())
                return yesterday[day].get(local.hour, 0.0) * QUARTER.total_seconds() / 3600

            return from_yesterday, "yesterday"
        return lambda t: 0.0, "none"

    def _on_vacation(self, moment: datetime) -> bool:
        vacation = self.runtime.vacation
        return vacation is not None and vacation.active_at(moment)

    def _vacation_load(self, local: datetime) -> float:
        """kWh per hour while away (B42): the learned vacation use, else the standby use of the normal profile."""
        kind, hour = day_type(local, self.workdays), local.hour
        if self.vacation_profile.counts[kind][hour] >= MIN_VACATION_COUNT:
            return self.vacation_profile.values[kind][hour]
        night = [self.profile.expected(k, h) for k in (WORKDAY, WEEKEND) for h in range(6)] if self.profile.mean_count else []
        return base_load(night, DEFAULT_LOAD_KWH_PER_HOUR)

    def _load(self, start: datetime, ahead: float) -> float:
        hours = QUARTER.total_seconds() / 3600
        if self._on_vacation(start):
            return self._vacation_load(dt_util.as_local(start)) * hours
        if self.profile.mean_count == 0:
            return DEFAULT_LOAD_KWH_PER_HOUR * hours
        local = dt_util.as_local(start)
        house = self.profile.forecast(day_type(local, self.workdays), local.hour, ahead, local.date().isoformat()) * hours
        return max(house + self._temperature_part(local)[0], 0.0)

    def _excluded(self, start: datetime, ahead: float) -> float:
        """Expected use of the excluded load (B41) in this quarter."""
        if self.excluded_profile.mean_count == 0 or self._on_vacation(start):
            return 0.0  # B42: the air conditioner is off while away
        local = dt_util.as_local(start)
        base = self.excluded_profile.forecast(day_type(local, self.workdays), local.hour, ahead) * QUARTER.total_seconds() / 3600
        return max(base + self._temperature_part(local)[1], 0.0)

    def _temperature_part(self, local: datetime) -> tuple[float, float]:
        """OPDRACHT-verbruikers-temperatuur step 2: kWh to add in this quarter for the outdoor
        temperature, (house part, excluded part). The correction of the day is split by the share
        of the consumers' use that the excluded profile holds (the rest is in the house profile)."""
        use = self.runtime.temperature_use
        if use is None or not use.enabled:
            return 0.0, 0.0
        corr = use.corrections(local.date().isoformat())
        if corr is None:
            return 0.0, 0.0
        q = QUARTER.total_seconds() / 3600
        quarter = corr["hours"][local.hour] * q
        free = corr.get("house_hours", [0.0] * 24)[local.hour] * q  # may run from the battery: all in the house
        share = 0.0
        if self.excluded_profile.mean_count and corr["baseline_kwh"] > 0:
            kind = day_type(local, self.workdays)
            excluded_day = sum(self.excluded_profile.expected(kind, h) for h in range(24))
            share = min(max(excluded_day / corr["baseline_kwh"], 0.0), 1.0)
        return quarter * (1 - share) + free, quarter * share

    def _buy(self, start: datetime, market: float) -> float:
        tariffs = self.runtime.tariffs
        assert tariffs is not None
        rates = tariffs.tariffs_for(dt_util.as_local(start).date())
        return rates.buy(billed_market(start, market, rates.resolution_minutes, self._markets_by_start.get), start)

    def _sell(self, start: datetime, market: float, daylight: bool) -> float:
        tariffs = self.runtime.tariffs
        assert tariffs is not None
        rates = tariffs.tariffs_for(dt_util.as_local(start).date())
        return rates.sell(billed_market(start, market, rates.resolution_minutes, self._markets_by_start.get), start, daylight)[0]

    def _remember_markets(self, pairs: Iterable[tuple[datetime, float]]) -> None:
        """Quarter prices by start, so an hourly supplier's quarter gets the hour's average (P4)."""
        self._markets_by_start = {start: price for start, price in pairs}

    def _daylight(self, moment: datetime) -> bool:
        return is_up(self.hass, moment)

    def _note_known(self, source: list[PriceSlot], now: datetime) -> None:
        for day in {dt_util.as_local(s.start).date() for s in source}:
            self.known_at.setdefault(day, now)
        for day in sorted(self.known_at)[:-3]:
            del self.known_at[day]

    def view(self) -> dict[str, Any]:
        """Prices and plan of today and tomorrow for the panel (SPEC-ui §3.2)."""
        assert self.price_entity is not None
        now = dt_util.utcnow()
        tz = dt_util.get_default_time_zone()
        state = price_state(self.hass, self.price_entity)
        source = market_slots(state.attributes) if state is not None else []
        prices = merge_reserve(source, self.reserve)
        self._remember_markets((p.start, p.price) for p in prices)
        outcome = self.outcome
        tomorrow = dt_util.as_local(now).date() + timedelta(days=1)
        why = None
        if outcome is not None:
            why = {"nl": reason(outcome, "nl", tz), "en": reason(outcome, "en", tz)}
        costs = self.runtime.costs
        history = costs.records_since(local_midnight(now, tz)) if costs is not None else None
        view = plan_view(
            outcome,
            prices,
            now,
            tz,
            buy=self._buy,
            sell=self._sell,
            daylight=self._daylight,
            tomorrow_known_at=self.known_at.get(tomorrow),
            reason=why,
            history=history,
            curtail_mode=self.curtail_mode,
            curtail=self.settings.curtail,
        )
        chart = self.price_forecast.chart()
        if chart is not None:
            # §3.5: the forecast quarters with their band (bare market and all-in), for a dashed line.
            for slot in chart["slots"]:
                start = datetime.fromisoformat(slot["start"])
                slot["buy"] = round(self._buy(start, slot["market"]), 5)
                slot["buy_low"] = round(self._buy(start, slot["low"]), 5)
                slot["buy_high"] = round(self._buy(start, slot["high"]), 5)
            chart["mode"] = self.price_forecast.mode
            chart["compare"] = self.price_forecast.compare
        view["price_forecast"] = chart
        use = self.runtime.temperature_use
        # OPDRACHT-verbruikers-temperatuur: a heat pump the battery may feed, as an ordinary consumer in Plan Nu.
        view["consumers"] = use.plan_consumers() if use is not None and use.enabled else []
        return view

    async def async_calculate(self) -> PlanOutcome | None:
        assert self.price_entity is not None
        now = dt_util.utcnow()
        tz = dt_util.get_default_time_zone()
        state = price_state(self.hass, self.price_entity)
        source = market_slots(state.attributes) if state is not None else []
        self._check_format(state, bool(source))
        self._note_known(source, now)
        reserve = remember(self.reserve, source, now)
        if [(s.start, s.price) for s in reserve] != [(s.start, s.price) for s in self.reserve]:
            self.reserve = reserve
            self._save(10)
        prices = merge_reserve(source, self.reserve)
        await self._check_days([dt_util.as_local(now).date() + timedelta(days=d) for d in range(3)])
        from_reserve = price_at(source, quarter_floor(now)) is None and price_at(prices, quarter_floor(now)) is not None
        markets = horizon_markets(prices, now, tz)
        self._remember_markets((p.start, p.price) for p in prices)
        previous = self.outcome
        if not markets:
            since = previous.no_prices_since if previous is not None and previous.state == PlanState.NO_PRICES else None
            self._publish(no_prices(now, since), {"price_entity": self.price_entity, "price_slots": len(prices)})
            return self.outcome
        battery = self._battery()
        if battery is None:
            return previous  # no battery data yet: try again next minute
        tariffs = self.runtime.tariffs
        assert tariffs is not None
        solar_fn, solar_source = self._solar()

        def horizon(markets_: Sequence[tuple[datetime, float, bool]]) -> list[Any]:
            return build_horizon(
                markets_,
                now,
                buy=self._buy,
                sell=self._sell,
                load=self._load,
                solar=solar_fn,
                daylight=self._daylight,
                excluded=self._excluded if self.excluded_entity else None,
            )

        extension = self.price_forecast.extend(markets, now, tz)
        with_forecast = extension is not None and bool(extension.used)
        if with_forecast and self.price_forecast.mode == MODE_USE:
            assert extension is not None
            markets = extension.markets
        slots = horizon(markets)
        prev_action = previous.action if previous is not None and previous.slots else Action.DELIVER
        settings = dataclasses.replace(
            self.settings,
            calibration_penalty=self.calibration.penalty(dt_util.utcnow()),
            no_deliver_slots=self._rest_slots(slots),
        )
        began = time.perf_counter()
        # OPDRACHT-zephyr-api-appliance-plan §2: what a preview of a planned run is placed on.
        self._appliance_inputs = (slots, battery, settings, prev_action)
        appliances = self.runtime.appliances
        if appliances is not None and appliances.planned:
            # B36: best start of every planned run on the whole plan, then plan with them.
            extra = await self.hass.async_add_executor_job(
                plan_appliances, slots, battery, now, settings, list(appliances.planned), appliances.planning_profiles(), prev_action
            )
            slots = with_appliances(slots, extra)
            appliances.published()
        flexible = self.runtime.flexible
        if flexible is not None and flexible.requests:
            # SPEC-zephyr-control Z2: flexible loads in the cheapest quarters within the grid room,
            # then in the horizon as loads the battery does not feed.
            from .core.flexible import place_all

            slots, flex_plans = place_all(slots, flexible.active(now), battery.grid_limits, now, flexible.plans)
            flexible.published(flex_plans, now)
        outcome = await self.hass.async_add_executor_job(make_plan, slots, battery, now, settings, prev_action)
        explain(outcome, settings, dt_util.get_default_time_zone(), indicative=with_forecast and self.price_forecast.mode == MODE_USE)
        outcome.duration_s = time.perf_counter() - began
        self.price_forecast.compare = None
        if with_forecast and self.price_forecast.mode != MODE_USE:
            # Indicative (§3.4): the plan's actions stay without the forecast; what it would do with it
            # goes to the diagnostics only.
            assert extension is not None
            other = await self.hass.async_add_executor_job(make_plan, horizon(extension.markets), battery, now, settings, prev_action)
            self.price_forecast.compare = {
                "action_without": outcome.action.value,
                "action_with": other.action.value,
                "first_action_differs": other.action is not outcome.action,
                "expected_cost_without": round(outcome.expected_cost, 3),
                "expected_cost_with": round(other.expected_cost, 3),
                "grid_charge_kwh_without": round(outcome.planned_grid_charge_kwh, 3),
                "grid_charge_kwh_with": round(other.planned_grid_charge_kwh, 3),
            }
        if from_reserve:
            outcome.state = PlanState.PRICE_RESERVE
        self._publish(
            outcome,
            {
                "price_entity": self.price_entity,
                "price_slots": len(source),
                "reserve_slots": len(self.reserve),
                "price_source": "reserve" if from_reserve else "source",
                "solar_source": solar_source,
                "solar_entities": solar_entities(self.hass, self.runtime.solar.forecast_entity) if self.runtime.solar is not None else [],
                # OPDRACHT-solcast-andere-dag-nl-namen §4: kWh per day the forecast holds.
                "solar_days": self.runtime.solar.forecast_days() if self.runtime.solar is not None else {},
                "solar_forecast_source": self.runtime.solar.source if self.runtime.solar is not None else None,
                "tariffs": tariffs.tariffs_for(dt_util.as_local(now).date()).source,
                "battery": {
                    "capacity_kwh": battery.capacity_kwh,
                    "soc": battery.soc,
                    "min_soc": battery.min_soc,
                    "max_soc": battery.max_soc,
                    "buffer": battery.buffer,
                    "usable_kwh": round(battery.battery().capacity_kwh, 3),
                    "energy_now_kwh": round(battery.energy_now, 3),
                    "charge_kw": battery.charge_kw,
                    "deliver_kw": battery.deliver_kw,
                    # Netgrens B.6: grid charging only in the room under these (kW, share of the house).
                    "grid_limits": [[round(g.kw, 3), round(g.house_share, 3)] for g in battery.grid_limits],
                    # OPDRACHT-herstart-standby §3.2.3: the set's own use in every quarter.
                    "self_use_w": round(battery.drain_kw * 1000, 1),
                    "eta_in": battery.eta_in,
                    "eta_out": battery.eta_out,
                },
                "profile_hours_learned": self.profile.mean_count,
                "profile_source": self.profile_source,
                "vacation": self._on_vacation(now),
                "day_types": {
                    d.isoformat(): (WORKDAY if w else WEEKEND) for d, w in sorted(self.workdays.items()) if d >= dt_util.now().date()
                },
                "previous_action": prev_action.value,
            },
        )
        return outcome

    def _check_format(self, state: State | None, parsed: bool) -> None:
        """A price sensor with a value but no readable slots is an error, not an empty list (§2.1, PT5)."""
        has_value = state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN, "")
        if not has_value or parsed:
            self._format_bad_since = None
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_PRICE_FORMAT)
            return
        now = dt_util.utcnow()
        if self._format_bad_since is None:
            self._format_bad_since = now
        if now - self._format_bad_since >= PRICE_FORMAT_GRACE:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_PRICE_FORMAT,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_PRICE_FORMAT,
                translation_placeholders={"entity": str(self.price_entity)},
            )

    def _check_profile(self) -> None:
        """OPDRACHT-tweeling-soc-profiel §2.3.4: 3 days in a row > 30 % above the profile."""
        low = self.profile.too_low
        if low and not self.profile_low:
            days = self.profile.low_days()
            measured = sum(d["measured_kwh"] for d in days)
            expected = sum(d["expected_kwh"] for d in days)
            LOGGER.info("Consumption profile looks too low: %.1f kWh measured, %.1f expected", measured, expected)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_PROFILE_LOW,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_PROFILE_LOW,
                translation_placeholders={"days": str(len(days)), "pct": str(round((measured / expected - 1) * 100)) if expected else "?"},
            )
        elif not low and self.profile_low:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_PROFILE_LOW)
        self.profile_low = low

    def _check_buffer(self, outcome: PlanOutcome) -> None:
        """B37: melding *buffer niet aangevuld* when the buffer is short and the plan refills it
        nowhere in the horizon (no moment where charging is cheaper than buying the shortfall
        later, and no solar), for at least 30 minutes, in Dynamic Forecasting. Gone as soon as
        the buffer is full again or the plan refills it."""
        info = outcome.buffer
        control = self.runtime.control
        forecasting = control is not None and control.engine.mode is Mode.FORECAST
        short = bool(info and info.get("short") and info.get("refill_at") is None and forecasting)
        now = dt_util.utcnow()
        if not short:
            if self.buffer_alert is not None or self._buffer_short_since is not None:
                ir.async_delete_issue(self.hass, DOMAIN, ISSUE_BUFFER)
            self._buffer_short_since, self.buffer_alert = None, None
            return
        assert info is not None
        self._buffer_short_since = self._buffer_short_since or now
        if now - self._buffer_short_since < BUFFER_ALERT_AFTER:
            return
        missing = max(float(info["kwh"]) - float(info["now_kwh"]), 0.0)
        alert = {
            "since": self._buffer_short_since.isoformat(timespec="seconds"),
            "buffer_kwh": info["kwh"],
            "now_kwh": info["now_kwh"],
            "short_kwh": round(missing, 2),
            "reason": info.get("reason", "no_cheap_moment"),
        }
        if self.buffer_alert is None:
            LOGGER.info("Buffer not refilled: %.2f of %.2f kWh, %s", info["now_kwh"], info["kwh"], alert["reason"])
        self.buffer_alert = alert
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_BUFFER,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_BUFFER,
            translation_placeholders={
                "now": f"{info['now_kwh']:.1f}".replace(".", ","),
                "buffer": f"{info['kwh']:.1f}".replace(".", ","),
                "short": f"{missing:.1f}".replace(".", ","),
            },
        )

    def _publish(self, outcome: PlanOutcome, inputs: dict[str, Any]) -> None:
        self.outcome = outcome
        self.inputs = inputs
        self._check_buffer(outcome)
        self._keep_ahead(outcome)
        self._note_changes(outcome)
        if outcome.slots:
            first = outcome.slots[0].start.isoformat()
            if first not in self.by_quarter:
                bat, step = outcome.battery, outcome.plan.steps[0]
                soc = round(bat.floor + step.energy_after / bat.capacity_kwh * 100, 1) if bat is not None and bat.capacity_kwh > 0 else None
                self.by_quarter[first] = (outcome.action.value, round(slot_cost(outcome.slots[0], step), 5), soc)
                for key in sorted(self.by_quarter)[:-8]:
                    del self.by_quarter[key]
        if self._last_snapshot is None or outcome.calculated_at - self._last_snapshot >= SNAPSHOT_EVERY:
            self._last_snapshot = outcome.calculated_at
            self.snapshots.append(
                {
                    "time": outcome.calculated_at.isoformat(timespec="seconds"),
                    "state": outcome.state,
                    "action": outcome.action.value,
                    "price_now": round(outcome.slots[0].buy, 4) if outcome.slots else None,
                    "soc": None if outcome.battery is None else outcome.battery.soc,
                    "grid_charging": outcome.action is Action.CHARGE,
                    "slots": len(outcome.slots),
                    "indicative_from": None if outcome.indicative_from is None else outcome.indicative_from.isoformat(),
                    "price_slots": inputs.get("price_slots"),
                    "make_room_kwh": round(sum(float((b.why or {}).get("room_kwh") or 0.0) for b in outcome.blocks), 2),
                }
            )
        for listener in list(self._listeners):
            listener()

    def _note_changes(self, outcome: PlanOutcome) -> None:
        """Per quarter the reason of the last plan run that changed its action (plan against reality)."""
        actions = {slot.start.astimezone(UTC).isoformat(): a.value for slot, a in zip(outcome.slots, outcome.plan.actions, strict=False)}
        if not actions:
            return
        reason = "start" if not self._last_actions else self.run_reason
        for key, action in actions.items():
            if self._last_actions.get(key) != action:
                self.changed_by[key] = reason
        self._last_actions = actions
        first = min(actions)
        for key in sorted(k for k in self.changed_by if k < first)[:-8]:
            del self.changed_by[key]

    def _keep_ahead(self, outcome: PlanOutcome) -> None:
        """Plan against reality: every plan overwrites tomorrow's expectations; at midnight they are fixed."""
        tz = dt_util.get_default_time_zone()
        today = outcome.calculated_at.astimezone(tz).date()
        tomorrow = today + timedelta(days=1)
        expected = expectations(outcome, tomorrow, tz)
        if expected:  # only with tomorrow's real prices (not the indicative pattern)
            self.ahead[tomorrow.isoformat()] = expected
            self._save(60)
        for key in [k for k in self.ahead if k < today.isoformat()]:
            del self.ahead[key]

    # --- the cost log and learning ------------------------------------------------------

    def quarter_closed(self, start: datetime, record: Mapping[str, Any], solar_known: bool) -> dict[str, Any]:
        """Learn from a closed cost quarter; return the plan fields for its record (B38)."""
        appliances = self.runtime.appliances
        self._learn_quarter(start, record, solar_known, appliances.take_energy() if appliances is not None else 0.0)
        self._save(30)
        key = dt_util.as_utc(start).isoformat()
        fields = record_fields(self.ahead.get(dt_util.as_local(start).date().isoformat(), {}).get(key))
        planned = self.by_quarter.get(key)
        if planned is not None:
            fields.update({"plan_action": planned[0], "plan_start_action": planned[0], "plan_cost": planned[1]})
            if key in self.changed_by:
                fields["plan_changed_why"] = self.changed_by[key]  # why the last plan that changed it ran
            if len(planned) > 2 and planned[2] is not None:
                fields["plan_soc"] = planned[2]  # what the plan valid at the start expected at the end
        return fields

    def _plugs(self) -> list[str]:
        appliances = self.runtime.appliances
        return appliances.plug_entities if appliances is not None else []

    def _learn_quarter(self, start: datetime, record: Mapping[str, Any], solar_known: bool, appliance_kwh: float = 0.0) -> None:
        local = dt_util.as_local(start)
        hour_start = local.replace(minute=0, second=0, microsecond=0).isoformat()
        if self.hour.get("start") != hour_start:
            self.hour = {"start": hour_start, "kwh": 0.0, "quarters": 0, "excluded_kwh": 0.0, "vacation": False}
        vacation = self.runtime.vacation
        if record.get("vacation") or (vacation is not None and vacation.was(start)):
            self.hour["vacation"] = True
        kwh = house_kwh(record, solar_known) if record.get("complete") else None
        if kwh is not None:
            excluded = float(record.get("excluded_kwh") or 0.0)
            # B41: the house without the excluded load; that load is learned apart.
            # B36: without the appliances on plugs too; their planned runs come on top.
            self.hour["kwh"] += max(kwh - excluded - appliance_kwh, 0.0)
            self.hour["excluded_kwh"] = self.hour.get("excluded_kwh", 0.0) + excluded
            self.hour["appliance_kwh"] = self.hour.get("appliance_kwh", 0.0) + min(appliance_kwh, max(kwh - excluded, 0.0))
            self.hour["quarters"] += 1
        if local.minute == 45:
            if self.hour["quarters"] == 4 and self.hour.get("vacation"):
                # B42: away hours go into the vacation profile only (house and air conditioner together).
                total = self.hour["kwh"] + self.hour.get("excluded_kwh", 0.0) + self.hour.get("appliance_kwh", 0.0)
                self.vacation_profile.learn(day_type(local, self.workdays), local.hour, total)
            elif self.hour["quarters"] == 4:
                self.profile.learn(day_type(local, self.workdays), local.hour, self.hour["kwh"], local.date().isoformat())
                self._check_profile()
                if self.excluded_entity:
                    self.excluded_profile.learn(day_type(local, self.workdays), local.hour, self.hour.get("excluded_kwh", 0.0))
            self.hour = {}

    def _battery_entity(self) -> str:
        registry = er.async_get(self.hass)
        found = registry.async_get_entity_id("sensor", DOMAIN, f"{self.entry_id}_power")
        return found or "sensor.zephyr_power"

    async def _check_days(self, days: list[date]) -> None:
        """Ask the Workday integration (action ``workday.check_date``) about days not known yet."""
        if not self.workday_entity:
            return
        for day in days:
            if day in self.workdays:
                continue
            try:
                response = await self.hass.services.async_call(
                    "workday",
                    "check_date",
                    {"entity_id": self.workday_entity, "check_date": day},
                    blocking=True,
                    return_response=True,
                )
            except Exception as err:  # Workday missing or not loaded: the weekday rule stays
                LOGGER.debug("Workday check for %s failed: %s", day, err)
                return
            answer = (response or {}).get(self.workday_entity)
            if isinstance(answer, Mapping) and "workday" in answer:
                self.workdays[day] = bool(answer["workday"])
        for old in [d for d in self.workdays if d < dt_util.now().date() - timedelta(days=LEARN_FROM_DAYS + 2)]:
            del self.workdays[old]

    async def _learn_from_recorder(self) -> int:
        """First fill from the recorder's hourly statistics (§2.3): house = import − export + solar − battery.

        Uses the cost log's DSMR counters, the solar counter and the mean of ZEPHYR's battery
        power. Only complete hours (every counter and the battery known) count. Returns the
        number of hours learned; the profile is replaced only from ``MIN_FILL_HOURS`` on.
        """
        costs = self.runtime.costs
        if costs is None or not costs.import_counters:
            self._fill_reason = "no_counters"
            return 0
        if "recorder" not in self.hass.config.components:
            self._fill_reason = "no_recorder"
            return 0
        battery = self._battery_entity()
        solar = costs.solar_entities
        excluded = self.excluded_entity
        appliances = self.runtime.appliances
        # §4: not waiting for the plugs' history; the background fill runs once more after it.
        self._fill_waits_for_plugs = appliances is not None and appliances.history_pending
        runs = appliances.run_energy_per_hour() if appliances is not None else {}
        ids = [
            *costs.import_counters,
            *costs.export_counters,
            battery,
            *solar,
            *dict.fromkeys(a.energy_entity for a in self.aircos),
        ]
        end = dt_util.now().replace(minute=0, second=0, microsecond=0)
        start = end - timedelta(days=LEARN_FROM_DAYS)
        stats = await hourly_statistics(self.hass, start, end, ids)
        await self._check_days([start.date() + timedelta(days=d) for d in range(LEARN_FROM_DAYS + 1)])
        modes: dict[str, list[tuple[datetime, str | None]] | None] = {}
        for airco in self.aircos:
            modes[airco.id] = await climate_history(self.hass, start, end, airco.climate_entity) if airco.climate_entity else None

        def by_hour(entity: str, field: str) -> dict[float, float]:
            out: dict[float, float] = {}
            for row in stats.get(entity, []):
                value = row.get(field)
                begin = row.get("start")
                if value is None or begin is None:
                    continue
                key = begin.timestamp() if isinstance(begin, datetime) else float(begin)
                out[key] = float(value)
            return out

        imports = [by_hour(e, "change") for e in costs.import_counters]
        exports = [by_hour(e, "change") for e in costs.export_counters]
        solar_parts = [by_hour(e, "change") for e in solar]
        battery_rows = by_hour(battery, "mean")
        if not battery_rows:
            # §5: without the battery's history no hour is complete; say so instead of nothing.
            self._fill_reason = "no_battery_history"
            LOGGER.debug("Recorder has no hourly statistics of the battery power: no consumption profile from it")
            return 0
        groups = meter_groups(self.aircos)
        excluded_rows = {g.key: by_hour(g.energy_entity, "change") for g in groups}
        hours: list[HourEnergy] = []
        for key, mean_w in battery_rows.items():
            parts = [rows.get(key) for rows in imports + exports]
            suns = [rows.get(key) for rows in solar_parts]
            sun = None if any(s is None for s in suns) else sum(s for s in suns if s is not None)
            if any(p is None for p in parts) or sun is None:
                continue
            begin = dt_util.utc_from_timestamp(key)
            vacation = self.runtime.vacation
            if vacation is not None and vacation.was(begin):
                continue  # B42: not into the normal profile
            aside = 0.0
            used_all = [(g, excluded_rows[g.key].get(key)) for g in groups]
            if any(used is None for _, used in used_all):
                continue  # the house without the excluded loads is unknown for this hour
            for group, used in used_all:
                # A shared meter runs excluded while any of its climates does (at most the whole hour).
                histories = [modes.get(a.id) for a in group.members]
                if any(h is None for h in histories):
                    share = 1.0
                else:
                    end_h = begin + timedelta(hours=1)
                    # OPDRACHT-airco-standen: each member with its own modes.
                    share = min(
                        1.0,
                        sum(
                            blocked_share(h, begin, end_h, a.excluded_modes)
                            for a, h in zip(group.members, histories, strict=True)
                            if h is not None
                        ),
                    )
                aside += max(used or 0.0, 0.0) * share
            n = len(imports)
            hours.append(
                HourEnergy(
                    start=dt_util.as_local(begin),
                    import_kwh=sum(p for p in parts[:n] if p is not None),
                    export_kwh=sum(p for p in parts[n:] if p is not None),
                    solar_kwh=sun,
                    battery_kwh=mean_w / 1000,
                    excluded_kwh=aside,
                    # B36: the plugs' use in real runs (known from the recorder's raw history);
                    # pulses of something else on a plug (a boiling-water tap) stay in the house.
                    appliance_kwh=runs.get(begin, 0.0),
                )
            )
        if len(hours) < MIN_FILL_HOURS:
            self._fill_reason = "too_few_hours"
            LOGGER.debug("Recorder gave %s complete hours for the consumption profile: too few", len(hours))
            return len(hours)
        self.profile = profile_from_history(hours, workdays=self.workdays)
        if excluded:
            self.excluded_profile = profile_from_history(hours, excluded=True, workdays=self.workdays)
        self.hour = {}
        self.profile_source = f"recorder ({len(hours)} h)"
        LOGGER.debug("Consumption profile filled from %s recorder hours", len(hours))
        self._save(10)
        return len(hours)

    async def _learn_from_history(self) -> None:
        costs = self.runtime.costs
        if costs is None:
            return
        today = dt_util.now().date()
        records = await costs.async_records(today - timedelta(days=LEARN_FROM_DAYS), today)
        solar_known = bool(costs.solar_entities)
        for record in records:
            self._learn_quarter(datetime.fromisoformat(record["start"]), record, solar_known)
        if records:
            self.profile_source = "cost log"
            LOGGER.debug("Consumption profile filled from %s cost quarters", len(records))
            self._save(10)

    def _rest_slots(self, slots: Sequence[HorizonSlot]) -> int:
        """Slots that start inside the calibration rest (scan #9): the engine does not deliver then."""
        since = self.calibration.resting_since
        if since is None:
            return 0
        until = since + REST_MAX
        return sum(1 for slot in slots if slot.start < until)

    def _calibration_tick(self, now: datetime) -> None:
        """SPEC-planner §3.5: track the last full battery, raise the limit when due, rest at 100 %."""
        totals = self.runtime.totals()
        reports = [c.data.report for c in self.runtime.coordinators.values() if c.data is not None and c.data.report is not None]
        calibrating = any(r.calibrating for r in reports)
        was = (self.calibration.active(now), self.calibration.resting)
        event = self.calibration.update(now, totals.soc if totals.sets_online else None, calibrating)
        state = (self.calibration.active(now), self.calibration.resting)
        control = self.runtime.control
        if control is not None:
            control.set_calibration(*state)
        if state[1] != was[1]:
            self.async_request()  # the rest began or ended: plan with or without it (scan #9)
        if event is not None:
            LOGGER.info("Calibration: %s (%s)", event, self.calibration.view(now))
            self._save(5)
        if state != was:
            self.async_request()

    async def async_flush(self) -> None:
        """Write the planner's memory now (unload, reload): a save still waiting on its delay would
        otherwise be lost, and the next start would load the file from before it (the profile
        hours, the price reserve and the calibration count of the last minutes)."""
        if self._loaded:
            await self._store.async_save(self._data())

    def _save(self, delay: float) -> None:
        """Save the planner's memory, but never before it was loaded.

        28-11: a save scheduled before ``async_start`` (a plan run asked for while Home Assistant
        was still starting) left a pending write, and ``Store.async_load`` returns a pending write
        instead of the file: the planner loaded its own empty start state. Every restart so lost
        the calibration count, the profile (filled again from the recorder), the price reserve and
        the expectations.
        """
        if not self._loaded:
            self._save_after_load = True
            return
        self._store.async_delay_save(self._data, delay)

    def _data(self) -> dict[str, Any]:
        return {
            "calibration": self.calibration.as_dict(),
            "profile": self.profile.as_dict(),
            "hour": self.hour,
            "profile_source": self.profile_source,
            "excluded_entity": self.excluded_entity,
            "appliance_plugs": self._plugs(),
            "excluded_profile": self.excluded_profile.as_dict(),
            "vacation_profile": self.vacation_profile.as_dict(),
            "ahead": self.ahead,
            "reserve": [[s.start.isoformat(), s.end.isoformat(), s.price] for s in self.reserve],
            "profile_fill": self.profile_fill,
        }

    def diagnostics(self) -> dict[str, Any]:
        outcome = self.outcome
        return {
            "settings": {
                "wear_cost": self.settings.wear_cost,
                "grid_charge_cost": self.settings.grid_charge_cost,
                "charge_start_cost": self.settings.charge_start_cost,
                "allow_export": self.settings.allow_export,
                "load_margin": self.settings.load_margin,
                "buffer": self.buffer,
                "buffer_alert": self.buffer_alert,
                "steps": self.settings.steps,
            },
            "inputs": self.inputs,
            # OPDRACHT-snelle-opstart §5; without the entities of the inputs (B18).
            "profile_fill": {k: v for k, v in self.profile_fill.items() if k != "inputs"}
            | {"running": self._fill_task is not None and not self._fill_task.done()},
            "outcome": None if outcome is None else outcome.summary(),
            "blocks": [] if outcome is None else [b.as_dict() for b in outcome.blocks],
            "why_notes": [] if outcome is None else outcome.why_notes,
            # OPDRACHT-waarom-ruimte-maken: per day the blocks that make room, and the solar forecast behind them.
            "make_room": None
            if outcome is None
            else {"days": room_days(outcome, dt_util.get_default_time_zone()), "solar_source": self.inputs.get("solar_source")},
            "timeline": [] if outcome is None else self._private_timeline(outcome.timeline()),
            "snapshots": list(self.snapshots),
            "profile": self.profile.as_dict(),
            "profile_check": {
                "too_low": self.profile.too_low,
                "days": self.profile.low_days(),
                "day_steering": round(self.profile.day_steering(dt_util.now().date().isoformat()), 3),
                "steering": round(self.profile.steering(), 3),
            },
            "excluded_profile": None if not self.excluded_entity else self.excluded_profile.as_dict(),
            "appliance_plugs": self._plugs(),
            "calibration": self.calibration.view(dt_util.utcnow()),
            "vacation_profile": self.vacation_profile.as_dict() if self.vacation_profile.mean_count else None,
            "vacation": None if self.runtime.vacation is None else self.runtime.vacation.diagnostics(),
            "planned_quarters": self.by_quarter,
            "price_forecast": self.price_forecast.diagnostics(self._actual_market),
        }

    def _private_timeline(self, timeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Forecast prices stay private (jeroen.nl terms): no prices on forecast quarters in the diagnostics."""
        ext = self.price_forecast.last
        if ext is None or not ext.used or self.price_forecast.mode != MODE_USE:
            return timeline
        first = ext.used[0].start.isoformat()
        return [{**q, "buy": None, "sell": None} if str(q.get("start", "")) >= first else q for q in timeline]

    def _tax_parts(self) -> tuple[float, float]:
        """(energy tax excl. VAT, VAT rate) of today, for the forecast checks."""
        tariffs = self.runtime.tariffs
        if tariffs is None:
            return 0.09161, 0.21
        today = tariffs.tariffs_for(dt_util.now().date())
        return today.energy_tax, today.vat / 100

    def forecast_panel(self) -> dict[str, Any]:
        """The quality of the price forecast for the Diagnose tab (OPDRACHT-prijsverwachting §2.6)."""
        return self.price_forecast.panel(self._actual_market)

    def _actual_market(self, moment: datetime) -> float | None:
        """The real (Nord Pool) market price of a past quarter, from the cost log (forecast quality)."""
        costs = self.runtime.costs
        if costs is None:
            return None
        record = costs._record_at(moment)
        if record is None or record.get("price_source") not in (None, "nordpool"):
            return None
        market = record.get("market")
        return None if market is None else float(market)


def _price_key(state: State | None) -> tuple[Any, ...]:
    """What makes new prices: the number of slots and the first start of today and tomorrow."""
    if state is None:
        return ()
    key: list[Any] = [state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN)]
    for name in ("raw_today", "raw_tomorrow", "prices_today", "prices_tomorrow"):  # Nord Pool, ENTSO-e
        items = state.attributes.get(name) or []
        first = (items[0].get("start") or items[0].get("time")) if items and isinstance(items[0], Mapping) else None
        key += [len(items), str(first)]
    return tuple(key)


async def climate_history(hass: HomeAssistant, start: datetime, end: datetime, entity: str) -> list[tuple[datetime, str | None]]:
    """``hvac_mode`` changes of a climate entity from the recorder, oldest first (with the state at ``start``)."""
    from homeassistant.components.recorder.history import state_changes_during_period
    from homeassistant.helpers.recorder import get_instance

    result = await get_instance(hass).async_add_executor_job(
        partial(state_changes_during_period, hass, start, end, entity, no_attributes=True, include_start_time_state=True)
    )
    return [
        (state.last_changed, None if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN) else state.state) for state in result.get(entity, [])
    ]


async def hourly_statistics(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
    """Hourly statistics (change for counters, mean for power) from the recorder."""
    from homeassistant.components.recorder.statistics import statistics_during_period
    from homeassistant.helpers.recorder import get_instance

    result = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        end,
        set(ids),
        "hour",
        {"energy": "kWh", "power": "W"},
        {"change", "mean"},
    )
    return {key: [dict(row) for row in rows] for key, rows in result.items()}


def _slots_from_store(data: Any) -> list[PriceSlot]:
    out: list[PriceSlot] = []
    for item in data or []:
        try:
            start, end, price = item
            out.append(PriceSlot(datetime.fromisoformat(start), datetime.fromisoformat(end), float(price)))
        except (TypeError, ValueError):
            continue
    return out
