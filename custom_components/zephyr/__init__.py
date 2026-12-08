"""ZEPHYR: Home Assistant integration for Zendure home batteries.

Shadow mode by default (ZEPHYR computes what it would do); live control with
``switch.zephyr_control`` (M4b).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import translation
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CURTAIL_INVERTERS,
    CONF_GRID_PHASES,
    CONF_LIVE_OFF_AFTER_RESTART,
    CONF_P1_PHASE,
    CONF_P1_PHASE_EXPORT,
    CONF_PRICE_ALL_IN,
    CONF_PRICE_ENTITY,
    CONF_SOLAR_ENERGY,
    CONF_TARIFF_MARKUP_EXPORT,
    CONF_TARIFF_MARKUP_IMPORT,
    CONF_TARIFF_SUPPLIER,
    DOMAIN,
    GRID_PHASES_ONE,
    GRID_PHASES_THREE,
    LOGGER,
    OLD_CURTAIL_KEYS,
    OLD_SOLAR_ENERGY,
    REMOVED_PRICE_WINDOW_KEYS,
    SUBENTRY_SET,
    TARIFF_OWN,
    installation_model,
)
from .coordinator import SetCoordinator
from .core.totals import CostFlows, Totals, compute_totals, cost_flows

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.DATETIME,
    Platform.BUTTON,
    Platform.NUMBER,
]

if TYPE_CHECKING:
    from .appliances import ApplianceManager
    from .control import ZephyrControl
    from .cost_recorder import CostRecorder
    from .curtail import CurtailManager
    from .elsewhere import Elsewhere
    from .energy_recorder import EnergyRecorder
    from .pack_recorder import PackRecorder
    from .planner_runner import PlanRunner
    from .prices import CoreNordPool
    from .shadow_store import ShadowStore
    from .solar_recorder import SolarRecorder
    from .stroom_devices import StroomDevices
    from .tariff_provider import TariffProvider
    from .temperature_use import TemperatureUse
    from .vacation import VacationManager


@dataclass(slots=True)
class ZephyrRuntime:
    """Runtime objects of one ZEPHYR installation."""

    coordinators: dict[str, SetCoordinator] = field(default_factory=dict)
    installation_device_id: str | None = None
    """Device id of the installation device: the parent of the set and appliance devices."""
    control: ZephyrControl | None = None
    solar: SolarRecorder | None = None
    costs: CostRecorder | None = None
    tariffs: TariffProvider | None = None
    supplier_ahead: Any = None
    """A supplier's price sensor: its prices ahead (``supplier_prices.SupplierAhead``)."""
    planner: PlanRunner | None = None
    packs: PackRecorder | None = None
    vacation: VacationManager | None = None
    energy: EnergyRecorder | None = None
    curtail: CurtailManager | None = None
    appliances: ApplianceManager | None = None
    flexible: Any = None
    """Flexible loads (``flexible.FlexibleManager``, SPEC-zephyr-control Z2)."""
    control_states: Any = None
    """What the loads of ZEPHYR Control do now (``control_loads.ControlStateListener``, Z5)."""
    prices: CoreNordPool | None = None
    """Prices from HA's own Nord Pool integration, when the price sensor is one of its sensors."""
    house: StroomDevices | None = None
    elsewhere: Elsewhere | None = None
    """The same set as a device of another integration (scan #6)."""
    temperature_use: TemperatureUse | None = None
    """OPDRACHT-verbruikers-temperatuur: consumers whose use follows the outdoor temperature."""
    shadow_store: ShadowStore | None = None
    """Per-set history, events, grid rows and distributor numbers over a reload or restart (M7b)."""
    """Consumers in view on the screen Stroom (plugs of the appliances, airco)."""
    options: dict[str, Any] = field(default_factory=dict)
    """The options in use; a change of only live fields is applied without a reload (UI-7)."""
    quiet_updates: int = 0
    """Subentry updates that only change how a set is shown (name, phase): no reload for those."""
    setup: dict[str, float] = field(default_factory=dict)
    """Seconds per setup step (OPDRACHT-snelle-opstart §6), for the diagnostics."""

    def totals(self) -> Totals:
        return compute_totals((c.snapshot() for c in self.coordinators.values()), time.monotonic())

    def cost_flows(self) -> CostFlows | None:
        """Battery and set-PV flows for the cost log (B44 T0)."""
        return cost_flows((c.snapshot() for c in self.coordinators.values()), time.monotonic())


type ZephyrConfigEntry = ConfigEntry[ZephyrRuntime]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_TEST_COMMAND = "test_command"
SERVICE_MEASURE_SMALL_POWER = "measure_small_power"
TEST_COMMAND_SCHEMA = vol.Schema(
    {
        vol.Required("power"): vol.All(vol.Coerce(int), vol.Range(min=-2400, max=2400)),
        vol.Optional("duration", default=60): vol.All(vol.Coerce(float), vol.Range(min=1, max=60)),
    }
)

SERVICE_EXPORT_COSTS = "export_costs"
EXPORT_COSTS_SCHEMA = vol.Schema({vol.Optional("start"): cv.date, vol.Optional("end"): cv.date})

SERVICE_RECALCULATE = "recalculate"
PLAN_FLEXIBLE_SCHEMA = vol.Schema(
    {
        vol.Required("load"): vol.All(cv.string, vol.Length(min=1, max=64)),
        vol.Required("energy_kwh"): vol.All(vol.Coerce(float), vol.Range(min=0, max=200)),
        vol.Required("deadline"): cv.datetime,
        vol.Required("max_w"): vol.All(vol.Coerce(float), vol.Range(min=0, max=50000)),
        vol.Optional("min_w", default=0): vol.All(vol.Coerce(float), vol.Range(min=0, max=50000)),
        vol.Optional("earliest"): cv.datetime,
        vol.Optional("step_w", default=0): vol.All(vol.Coerce(float), vol.Range(min=0, max=50000)),
        vol.Optional("interruptible", default=True): cv.boolean,
        vol.Optional("min_block_min", default=15): vol.All(vol.Coerce(int), vol.Range(min=15, max=240)),
        vol.Optional("source", default="any"): vol.In(["any", "solar_only"]),
    }
)
REGISTER_LOAD_SCHEMA = vol.Schema(
    {
        vol.Required("load"): vol.All(cv.string, vol.Length(min=1, max=64)),
        vol.Required("kind"): vol.In(["airco", "heat_pump", "ev", "quooker", "other"]),
        vol.Required("energy_entity"): cv.entity_id,
        vol.Optional("power_entity"): cv.entity_id,
        vol.Optional("not_from_battery"): cv.boolean,
        vol.Optional("name"): vol.All(cv.string, vol.Length(max=64)),
    }
)
PLAN_APPLIANCE_SCHEMA = vol.Schema(
    {
        vol.Required("appliance"): cv.string,
        vol.Optional("runs", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=5)),
        vol.Optional("start_after"): cv.datetime,
        vol.Optional("done_before"): cv.datetime,
        vol.Optional("fixed_start"): cv.datetime,
        vol.Optional("preview", default=False): cv.boolean,
    }
)
SERVICE_RESET_PROFILE = "reset_profile"
RESET_PROFILE_SCHEMA = vol.Schema({vol.Optional("refill", default=True): cv.boolean})
SERVICE_GET_PLAN = "get_plan"
API_VERSION = 1
"""The contract with other integrations (docs/API.md). A new field is no new version; removing or
changing the meaning of one is (with a period in which the old version is still served)."""
API_FEATURES = (
    "get_plan",
    "plan_appliance",
    "clear_appliance",
    "appliance_start_event",
    "plan_flexible",
    "plan_changed_event",
    "grid_headroom",
    "register_load",
    "list_appliances",
    "appliance_plan",
    "appliance_preview",
)
"""What this ZEPHYR offers under ``API_VERSION``; new parts of the contract add a feature."""


def _planners(hass: HomeAssistant) -> list[PlanRunner]:
    planners = [
        e.runtime_data.planner
        for e in hass.config_entries.async_loaded_entries(DOMAIN)
        if e.runtime_data.planner is not None and e.runtime_data.planner.enabled
    ]
    if not planners:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_planner")
    return planners


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Actions of ZEPHYR (registered once, act on the loaded installation)."""

    async def test_command(call: ServiceCall) -> None:
        entries = [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if e.runtime_data.control is not None]
        if not entries:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
        for entry in entries:
            control = entry.runtime_data.control
            assert control is not None
            await control.async_test_command(call.data["power"], call.data["duration"])

    hass.services.async_register(DOMAIN, SERVICE_TEST_COMMAND, test_command, schema=TEST_COMMAND_SCHEMA)

    async def measure_small_power(call: ServiceCall) -> None:
        """OPDRACHT-meting-klein-vermogen: the series of small powers with one call (shadow mode only)."""
        entries = [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if e.runtime_data.control is not None]
        if not entries:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
        for entry in entries:
            control = entry.runtime_data.control
            assert control is not None
            refused = await control.small_power.async_start()
            if refused:
                first = refused[0]
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key=f"small_power_{first['code']}",
                    translation_placeholders={k: str(v) for k, v in first.items() if k != "code"},
                )

    hass.services.async_register(DOMAIN, SERVICE_MEASURE_SMALL_POWER, measure_small_power)

    async def export_costs(call: ServiceCall) -> ServiceResponse:
        """All stored quarters of the period as CSV in config/zephyr/ (default: this month)."""
        entries = [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if e.runtime_data.costs is not None]
        if not entries:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
        costs = entries[0].runtime_data.costs
        assert costs is not None
        end: date = call.data.get("end") or costs.period("today")[1]
        start: date = call.data.get("start") or end.replace(day=1)
        if start > end:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="export_period")
        result = await costs.async_export(start, end)
        return {"path": str(result["path"]), "rows": int(result["rows"])}

    hass.services.async_register(
        DOMAIN, SERVICE_EXPORT_COSTS, export_costs, schema=EXPORT_COSTS_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )

    async def recalculate(call: ServiceCall) -> None:
        """Make a new plan now (the panel and automations; otherwise every quarter)."""
        for planner in _planners(hass):
            planner.async_request()

    hass.services.async_register(DOMAIN, SERVICE_RECALCULATE, recalculate)

    async def reset_profile(call: ServiceCall) -> ServiceResponse:
        """Forget the learned consumption (PT9); by default fill it again from the recorder."""
        result: dict[str, Any] = {}
        for planner in _planners(hass):
            result = await planner.async_reset_profile(call.data["refill"])
        return result

    hass.services.async_register(
        DOMAIN, SERVICE_RESET_PROFILE, reset_profile, schema=RESET_PROFILE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )

    async def get_plan(call: ServiceCall) -> ServiceResponse:
        """The current plan (blocks, quarters, figures) for automations and templates."""
        response: ServiceResponse = _planners(hass)[0].plan_response()
        return response

    hass.services.async_register(DOMAIN, SERVICE_GET_PLAN, get_plan, supports_response=SupportsResponse.ONLY)

    async def get_api(call: ServiceCall) -> ServiceResponse:
        """The contract with other integrations (ZEPHYR Control, docs/API.md): its version and features."""
        from homeassistant.loader import async_get_integration

        integration = await async_get_integration(hass, DOMAIN)
        return {"api_version": API_VERSION, "zephyr_version": str(integration.version), "features": list(API_FEATURES)}

    hass.services.async_register(DOMAIN, "get_api", get_api, supports_response=SupportsResponse.ONLY)

    def _appliance(name: str) -> tuple[Any, Any]:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            manager = entry.runtime_data.appliances
            if manager is not None and (appliance := manager.by_name(name)) is not None:
                return manager, appliance
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_appliance", translation_placeholders={"name": name})

    async def plan_appliance(call: ServiceCall) -> ServiceResponse:
        """Announce runs of an appliance (B36); the planner advises the best start.

        The answer has per run the chosen start and costs (OPDRACHT-zephyr-api-appliance-plan),
        after the planner placed it. ``preview``: the same answer, nothing stored."""
        manager, appliance = _appliance(call.data["appliance"])
        args = (
            appliance.id,
            call.data.get("runs", 1),
            call.data.get("start_after"),
            call.data.get("done_before"),
            call.data.get("fixed_start"),
        )
        planner = manager.entry.runtime_data.planner
        if call.data.get("preview"):
            runs = manager.new_runs(*args)
            if planner is None or not await planner.async_preview_appliance(runs):
                raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_planner")
            return {"preview": True, "planned": [manager.run_view(r) for r in runs]}
        added = manager.plan(args[0], args[1], start_after=args[2], done_before=args[3], fixed_start=args[4])
        if planner is not None:
            await planner.async_wait()
        return {"planned": [manager.run_view(r) for r in added]}

    async def get_appliances(call: ServiceCall) -> ServiceResponse:
        """OPDRACHT-zephyr-api-appliances: the planned appliances, by their stable id."""
        out: list[Any] = []
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            manager = entry.runtime_data.appliances
            if manager is not None:
                out.extend(manager.contract_list())
        return {"appliances": out}

    hass.services.async_register(DOMAIN, "get_appliances", get_appliances, supports_response=SupportsResponse.ONLY)

    async def clear_appliance(call: ServiceCall) -> None:
        manager, appliance = _appliance(call.data["appliance"])
        manager.clear(appliance.id)

    hass.services.async_register(
        DOMAIN, "plan_appliance", plan_appliance, schema=PLAN_APPLIANCE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, "clear_appliance", clear_appliance, schema=vol.Schema({vol.Required("appliance"): cv.string}))

    def _flexible() -> tuple[Any, Any]:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            if entry.runtime_data.flexible is not None and entry.runtime_data.planner is not None:
                return entry.runtime_data.flexible, entry.runtime_data.planner
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_planner")

    async def plan_flexible(call: ServiceCall) -> ServiceResponse:
        """SPEC-zephyr-control Z2: an amount of energy before a deadline; the answer is its placement."""
        from .core.flexible import FlexRequest

        manager, planner = _flexible()
        now = dt_util.utcnow()
        deadline = dt_util.as_utc(call.data["deadline"])
        earliest = dt_util.as_utc(call.data["earliest"]) if call.data.get("earliest") else None
        if deadline <= now:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="deadline_past")
        min_w = float(call.data.get("min_w", 0))
        max_w = float(call.data["max_w"])
        if min_w > max_w:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="min_above_max")
        req = FlexRequest(
            load=call.data["load"],
            energy_kwh=float(call.data["energy_kwh"]),
            deadline=deadline,
            max_w=max_w,
            min_w=min_w,
            earliest=earliest,
            step_w=float(call.data.get("step_w", 0)),
            interruptible=bool(call.data.get("interruptible", True)),
            min_block_min=int(call.data.get("min_block_min", 15)),
            source=call.data.get("source", "any"),
        )
        manager.request(req)
        await planner.async_wait()
        plan = manager.plans.get(req.load)
        return (
            plan.as_dict()
            if plan is not None
            else {"load": req.load, "blocks": [], "kwh": 0.0, "need_kwh": req.energy_kwh, "cost": 0.0, "reachable": False}
        )

    async def clear_flexible(call: ServiceCall) -> None:
        manager, _planner = _flexible()
        manager.clear(call.data["load"])

    hass.services.async_register(
        DOMAIN, "plan_flexible", plan_flexible, schema=PLAN_FLEXIBLE_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, "clear_flexible", clear_flexible, schema=vol.Schema({vol.Required("load"): cv.string}))

    def _entry() -> Any:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            return entry
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")

    async def register_load(call: ServiceCall) -> ServiceResponse:
        """SPEC-zephyr-control Z5: a device Control drives becomes a large consumer of ZEPHYR."""
        from .control_loads import register_load as register
        from .core.control_loads import LoadRegistration

        nfb = call.data.get("not_from_battery")
        req = LoadRegistration(
            load=call.data["load"],
            kind=call.data["kind"],
            energy_entity=call.data["energy_entity"],
            power_entity=call.data.get("power_entity"),
            not_from_battery=None if nfb is None else bool(nfb),
            name=call.data.get("name"),
        )
        return register(hass, _entry(), req)

    async def unregister_load(call: ServiceCall) -> ServiceResponse:
        from .control_loads import unregister_load as unregister

        return unregister(hass, _entry(), call.data["load"])

    hass.services.async_register(
        DOMAIN, "register_load", register_load, schema=REGISTER_LOAD_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN,
        "unregister_load",
        unregister_load,
        schema=vol.Schema({vol.Required("load"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    from .websocket_api import async_setup as async_setup_websocket

    async_setup_websocket(hass)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry[Any]) -> bool:
    """1.2: live control stays on after a restart by default (the test-phase setting is turned off once).

    1.4: grid connection (one or three phases), from the per-phase sensors already filled in.

    1.6: the solar production counter becomes a list (``solar_energy_entities``).

    1.7: the curtailed inverter becomes a list (``curtail_inverters``).

    1.3 (P4): energy tax and VAT come from the central table, the solar bonus from the supplier;
    the margins are overrides (empty = the table's value). With a supplier the old margin fields
    (always stored, often 0) are dropped, so the table applies; own tariffs keep theirs."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        options = {**entry.options, CONF_LIVE_OFF_AFTER_RESTART: False}
        hass.config_entries.async_update_entry(entry, options=options, minor_version=2)
    if entry.minor_version < 3:
        options = dict(entry.options)
        for key in ("tariff_energy_tax", "tariff_vat", "tariff_solar_bonus"):
            options.pop(key, None)
        if options.get(CONF_TARIFF_SUPPLIER, TARIFF_OWN) != TARIFF_OWN:
            options.pop(CONF_TARIFF_MARKUP_IMPORT, None)
            options.pop(CONF_TARIFF_MARKUP_EXPORT, None)
        hass.config_entries.async_update_entry(entry, options=options, minor_version=3)
    if entry.minor_version < 4:
        # 1.4: grid connection; who already filled in per-phase sensors has three phases.
        options = dict(entry.options)
        if CONF_GRID_PHASES not in options:
            filled = any(options.get(k) for k in (*CONF_P1_PHASE, *CONF_P1_PHASE_EXPORT))
            options[CONF_GRID_PHASES] = GRID_PHASES_THREE if filled else GRID_PHASES_ONE
        hass.config_entries.async_update_entry(entry, options=options, minor_version=4)
    if entry.minor_version < 5:
        # 1.5 (0.8.152): zero-meter control no longer has a price window or a reserve (1-12).
        options = {k: v for k, v in entry.options.items() if k not in REMOVED_PRICE_WINDOW_KEYS}
        hass.config_entries.async_update_entry(entry, options=options, minor_version=5)
    if entry.minor_version < 6:
        # 1.6 (OPDRACHT-zonteller-meerdere): the solar counter becomes a list of counters.
        options = {k: v for k, v in entry.options.items() if k != OLD_SOLAR_ENERGY}
        old = entry.options.get(OLD_SOLAR_ENERGY)
        if old and CONF_SOLAR_ENERGY not in options:
            options[CONF_SOLAR_ENERGY] = [old] if isinstance(old, str) else list(old)
        hass.config_entries.async_update_entry(entry, options=options, minor_version=6)
    if entry.minor_version < 7:
        # 1.7 (OPDRACHT-afknijpen-meerdere-omvormers): the one switch / limit becomes a list.
        from .core.curtail_inverters import from_legacy

        options = {k: v for k, v in entry.options.items() if k not in OLD_CURTAIL_KEYS}
        if CONF_CURTAIL_INVERTERS not in options:
            items = from_legacy(entry.options)
            if items:
                options[CONF_CURTAIL_INVERTERS] = items
        hass.config_entries.async_update_entry(entry, options=options, minor_version=7)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ZephyrConfigEntry) -> bool:
    """Set up ZEPHYR: one reader per set, then the entities."""
    # The installation device must exist before set devices refer to it.
    # Its name is translated (*ZEPHYR Applicatie*); the cache must hold the device texts first.
    await translation.async_get_translations(hass, hass.config.language, "device", {DOMAIN})
    installation = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        translation_key="installation",
        manufacturer="ZEPHYR",
        model=installation_model(hass.config.language),
    )
    runtime = ZephyrRuntime(options=dict(entry.options))
    runtime.installation_device_id = installation.id
    began = mark = time.monotonic()

    def lap(step: str) -> None:
        """OPDRACHT-snelle-opstart §6: how long each setup step took."""
        nonlocal mark
        now = time.monotonic()
        runtime.setup[step] = round(runtime.setup.get(step, 0.0) + now - mark, 2)
        mark = now

    for subentry in entry.subentries.values():
        if subentry.subentry_type != SUBENTRY_SET:
            continue
        coordinator = SetCoordinator(hass, entry, subentry)
        await coordinator.async_refresh()  # never raises; an unreachable set starts offline
        runtime.coordinators[subentry.subentry_id] = coordinator
    lap("sets")
    from .control import ZephyrControl

    runtime.control = ZephyrControl(hass, entry, runtime)
    from .cost_recorder import CostRecorder
    from .prices import CoreNordPool
    from .tariff_provider import TariffProvider

    runtime.prices = CoreNordPool(
        hass,
        entry.options.get(CONF_PRICE_ENTITY),
        lambda: runtime.planner.async_request("prices") if runtime.planner is not None else None,
    )
    entry.async_on_unload(await runtime.prices.async_start())
    lap("prices")
    runtime.tariffs = TariffProvider(hass, entry.entry_id, dict(entry.options))
    if entry.options.get(CONF_PRICE_ALL_IN):
        from .prices import set_all_in

        entry.async_on_unload(set_all_in(entry.options.get(CONF_PRICE_ENTITY), runtime.tariffs.tariffs_for))
    from .price_sources import supplier_platform

    if (platform := supplier_platform(hass, entry.options.get(CONF_PRICE_ENTITY))) is not None:
        # A supplier's all-in sensor (Tibber …): now from the sensor, ahead from Tibber's own prices
        # or EnergyZero (OPDRACHT-prijsbron-all-in-dubbel, new decision).
        from .prices import set_supplier
        from .supplier_prices import SupplierAhead

        runtime.supplier_ahead = SupplierAhead(hass, entry.options[CONF_PRICE_ENTITY], runtime.tariffs.tariffs_for, platform)
        entry.async_on_unload(set_supplier(entry.options[CONF_PRICE_ENTITY], runtime.supplier_ahead))
        entry.async_on_unload(runtime.supplier_ahead.async_start())
    runtime.costs = CostRecorder(hass, entry.entry_id, dict(entry.options), runtime, runtime.tariffs)
    from .planner_runner import PlanRunner

    planner = PlanRunner(hass, entry.entry_id, dict(entry.options), runtime)
    runtime.planner = planner if planner.enabled else None
    from .vacation import VacationManager

    runtime.vacation = VacationManager(hass, entry.entry_id, dict(entry.options))
    entry.async_on_unload(await runtime.vacation.async_start())
    if runtime.planner is not None:
        entry.async_on_unload(
            runtime.vacation.async_add_listener(lambda: runtime.planner.async_request("settings") if runtime.planner is not None else None)
        )
    lap("vacation")
    from .appliances import ApplianceManager

    runtime.appliances = ApplianceManager(hass, entry)
    entry.async_on_unload(
        await runtime.appliances.async_start(runtime.planner.async_request if runtime.planner is not None else lambda: None)
    )
    lap("appliances")
    from .flexible import FlexibleManager

    runtime.flexible = FlexibleManager(hass, entry.entry_id)
    entry.async_on_unload(
        await runtime.flexible.async_start(lambda: runtime.planner.async_request("settings") if runtime.planner is not None else None)
    )
    from .control_loads import ControlStateListener

    runtime.control_states = ControlStateListener(hass)
    entry.async_on_unload(runtime.control_states.async_start())
    from .stroom_devices import StroomDevices

    runtime.house = StroomDevices(hass, entry.entry_id, runtime)
    entry.async_on_unload(await runtime.house.async_start())
    from .energy_recorder import EnergyRecorder

    runtime.energy = EnergyRecorder(hass, entry.entry_id, runtime)
    entry.async_on_unload(await runtime.energy.async_start())
    lap("house")
    entry.runtime_data = runtime
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    from . import foreign

    foreign.check(hass, entry.options)
    entry.async_on_unload(lambda: ir.async_delete_issue(hass, DOMAIN, foreign.ISSUE_ID))
    from .elsewhere import Elsewhere

    runtime.elsewhere = Elsewhere(hass, runtime)
    entry.async_on_unload(runtime.elsewhere.async_start())
    lap("elsewhere")
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    lap("platforms")
    entry.async_on_unload(runtime.control.async_start())
    from .shadow_store import ShadowStore

    runtime.shadow_store = ShadowStore(hass, entry.entry_id, runtime)
    # A handed-over engine (reload) keeps its own distributor; after a restart it comes from storage.
    # Read back in a task (OPDRACHT-tweeling-drift-dagtotalen §C: 11.8 s of the start-up at one tester).
    # The first save comes only after SAVE_EVERY, long after the restore.
    entry.async_create_task(
        hass, runtime.shadow_store.async_restore(distributor_too=not runtime.control.handed_over), "zephyr: shadow data"
    )
    entry.async_on_unload(runtime.shadow_store.async_start())
    lap("shadow")
    entry.async_on_unload(await runtime.tariffs.async_start())
    entry.async_on_unload(await runtime.costs.async_start())
    entry.async_on_unload(runtime.costs.async_add_listener(runtime.control.on_cost_quarter))
    lap("costs")
    from .price_sources import async_schedule as price_source_checks

    for unsub in price_source_checks(hass, entry):
        entry.async_on_unload(unsub)

    from .curtail import CurtailManager

    runtime.curtail = CurtailManager(hass, dict(entry.options), runtime)
    entry.async_on_unload(await runtime.curtail.async_start())
    from .pack_recorder import PackRecorder

    runtime.packs = PackRecorder(hass, entry.entry_id, runtime)
    entry.async_on_unload(await runtime.packs.async_start())
    from .solar_recorder import SolarRecorder

    runtime.solar = SolarRecorder(hass, entry.entry_id, dict(entry.options))
    if runtime.solar.enabled:
        entry.async_on_unload(await runtime.solar.async_start())
    from .temperature_use import TemperatureUse

    runtime.temperature_use = TemperatureUse(hass, entry.entry_id, dict(entry.options), runtime)
    if runtime.temperature_use.enabled:
        entry.async_on_unload(await runtime.temperature_use.async_start())
    lap("recorders")
    if runtime.planner is not None:
        entry.async_on_unload(await runtime.planner.async_start())
    lap("planner")
    from .panel import async_register_panel

    await async_register_panel(hass, entry.entry_id)
    lap("panel")
    runtime.setup["total"] = round(time.monotonic() - began, 2)
    LOGGER.debug("Setup took %.1f s: %s", runtime.setup["total"], runtime.setup)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ZephyrConfigEntry) -> bool:
    from .panel import async_remove_panel

    async_remove_panel(hass, entry.entry_id, final=entry.disabled_by is not None)
    if entry.runtime_data.shadow_store is not None:
        await entry.runtime_data.shadow_store.async_save()
    if entry.runtime_data.costs is not None:
        await entry.runtime_data.costs.async_save()
    if entry.runtime_data.appliances is not None:
        await entry.runtime_data.appliances.async_flush()  # the scanned plugs (OPDRACHT-snelle-opstart §3)
    if entry.runtime_data.planner is not None:
        await entry.runtime_data.planner.async_flush()  # not on a delayed timer (release test)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ZephyrConfigEntry) -> None:
    from .handover import take
    from .panel import async_remove_panel

    handover = take(hass, entry.entry_id)
    if handover is not None and handover.live:
        # Removed while live: the unload parked the control for a reload; the sets go to 0 W now.
        await handover.zero()

    async_remove_panel(hass, entry.entry_id, final=True)


async def _async_options_updated(hass: HomeAssistant, entry: ZephyrConfigEntry) -> None:
    """Apply settings live; reload only for sources or anything that is not a known live setting (SPEC-ui §3.4)."""
    from .settings_schema import BY_KEY

    runtime = entry.runtime_data
    new = dict(entry.options)
    changed = {k for k in set(new) | set(runtime.options) if new.get(k) != runtime.options.get(k)}
    if not changed and runtime.quiet_updates > 0:
        # Name or phase of a set from the panel (zephyr/sets/update): applied already.
        runtime.quiet_updates -= 1
        return
    if not changed or any(k not in BY_KEY or BY_KEY[k].reload for k in changed):
        # No option changed (a set was added or renamed) or a source changed: start again.
        # The running control is handed over (handover.py); the log keeps why.
        if runtime.control is not None:
            runtime.control.reload_reason = sorted(changed) or ["sets"]
        await hass.config_entries.async_reload(entry.entry_id)
        return
    runtime.options = new
    from . import foreign

    foreign.check(hass, new)
    if runtime.control is not None:
        runtime.control.apply_options(new)
    if runtime.tariffs is not None:
        runtime.tariffs.apply_options(new)
    if runtime.planner is not None:
        runtime.planner.apply_options(new)
