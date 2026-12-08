"""Config flow: one ZEPHYR installation with up to six sets as subentries."""

from __future__ import annotations

from typing import Any, Literal

import voluptuous as vol
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentry,
    ConfigSubentryData,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .const import (
    CONF_ALL_SETS_ACTIVE,
    CONF_APPLIANCE_AFTER_WASH,
    CONF_APPLIANCE_ENERGY,
    CONF_APPLIANCE_FROM,
    CONF_APPLIANCE_KIND,
    CONF_APPLIANCE_NAME,
    CONF_APPLIANCE_PARTS,
    CONF_APPLIANCE_POWER,
    CONF_APPLIANCE_UNTIL,
    CONF_CALIBRATION_DAYS,
    CONF_CAPACITY_OVERRIDE,
    CONF_COST_EXPORT_COUNTERS,
    CONF_COST_IMPORT_COUNTERS,
    CONF_CURTAIL_IN_SHADOW,
    CONF_CURTAIL_MODE,
    CONF_CURTAIL_SWITCH_OFF,
    CONF_EQUAL_POWER,
    CONF_EXCLUDED_CLIMATE,
    CONF_EXCLUDED_ENERGY,
    CONF_EXCLUDED_MODES,
    CONF_FUSE_MARGIN,
    CONF_GRID_PHASES,
    CONF_GROUP_FUSE,
    CONF_HOST,
    CONF_LIVE_OFF_AFTER_RESTART,
    CONF_MAIN_FUSE,
    CONF_MAX_CHARGE_POWER,
    CONF_MAX_DELIVER_POWER,
    CONF_MAX_GRID_IMPORT,
    CONF_MAX_SOC,
    CONF_MIN_POWER_CHARGE,
    CONF_MIN_POWER_DELIVER,
    CONF_MIN_POWER_RESTART_MARGIN,
    CONF_MIN_SOC,
    CONF_NUMBER,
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
    CONF_PLAN_ALLOW_EXPORT,
    CONF_PLAN_BUFFER,
    CONF_PLAN_BUFFER_RELEASE,
    CONF_PLAN_CHARGE_START_COST,
    CONF_PLAN_GRID_CHARGE_COST,
    CONF_PLAN_LOAD_MARGIN,
    CONF_PLAN_WEAR_COST,
    CONF_PREFERRED_SET,
    CONF_PRICE_ALL_IN,
    CONF_PRICE_ENTITY,
    CONF_PRICE_FORECAST_ANCHOR,
    CONF_PRICE_FORECAST_DAYS,
    CONF_PRICE_FORECAST_ENTITY,
    CONF_PRICE_FORECAST_EPEX,
    CONF_PRICE_FORECAST_MODE,
    CONF_PRICE_FORECAST_VALUE,
    CONF_PRODUCT,
    CONF_SERIAL,
    CONF_SOLAR_ENERGY,
    CONF_SOLAR_FORECAST,
    CONF_SOLAR_MIN_ON,
    CONF_SOLAR_POWER,
    CONF_SOLAR_SHED,
    CONF_SOLAR_START_POWER,
    CONF_SOLAR_START_WINDOW,
    CONF_SOLAR_STOP_DELAY,
    CONF_SWAP_KWH,
    CONF_TARGET_GRID_CHARGE,
    CONF_TARGET_GRID_DELIVER,
    CONF_TARIFF_ADVANCE_MONTH,
    CONF_TARIFF_CERTIFICATES,
    CONF_TARIFF_COUNTRY,
    CONF_TARIFF_FIXED_FEED_IN,
    CONF_TARIFF_FIXED_FEED_IN_COST,
    CONF_TARIFF_FIXED_MONTH,
    CONF_TARIFF_FIXED_SUPPLY,
    CONF_TARIFF_FIXED_SUPPLY_OFFPEAK,
    CONF_TARIFF_GRID_AREA,
    CONF_TARIFF_MARKUP_EXPORT,
    CONF_TARIFF_MARKUP_EXPORT_IN_SALDO,
    CONF_TARIFF_MARKUP_IMPORT,
    CONF_TARIFF_OFFPEAK_FROM,
    CONF_TARIFF_REGION,
    CONF_TARIFF_SUPPLIER,
    CONF_VACATION_AWAY,
    CONF_WORKDAY_ENTITY,
    CURTAIL_MODES,
    CURTAIL_OFF,
    DEFAULT_EXCLUDED_MODES,
    DEFAULT_MIN_POWER_RESTART_MARGIN,
    DEFAULT_PLAN_BUFFER_RELEASE,
    DEFAULT_PLAN_CHARGE_START_COST,
    DEFAULT_PLAN_GRID_CHARGE_COST,
    DEFAULT_PLAN_WEAR_COST,
    DOMAIN,
    GRID_PHASES_ONE,
    GRID_PHASES_THREE,
    HVAC_MODE_CHOICES,
    MAX_SETS,
    OFFPEAK_FROM,
    P1_SOURCE_PAIR,
    P1_SOURCE_SINGLE,
    SUBENTRY_APPLIANCE,
    SUBENTRY_SET,
    TARIFF_COUNTRIES,
    TARIFF_FIXED,
    TARIFF_OWN,
    TARIFF_REGIONS,
)
from .core.appliances import DISHWASHER, WASHER
from .core.appliances import KINDS as APPLIANCE_KINDS
from .core.appliances import OTHER as OTHER_APPLIANCE
from .core.client import ZendureClient, ZendureError
from .core.device_table import model_info, set_capacity
from .core.models import SetReport
from .core.settings import Settings

HOST_SCHEMA = vol.Schema({vol.Required(CONF_HOST): str})


class CannotConnect(Exception):
    """The set could not be reached or did not give a usable report."""


async def _probe(hass: HomeAssistant, host: str) -> SetReport:
    client = ZendureClient(host, async_get_clientsession(hass))
    try:
        return await client.get_report()
    except ZendureError as err:
        raise CannotConnect from err


def _set_subentries(entry: ConfigEntry[Any]) -> list[ConfigSubentry]:
    return [s for s in entry.subentries.values() if s.subentry_type == SUBENTRY_SET]


def _free_number(entry: ConfigEntry[Any] | None) -> int | None:
    used = {int(s.data[CONF_NUMBER]) for s in _set_subentries(entry)} if entry else set()
    return next((n for n in range(1, MAX_SETS + 1) if n not in used), None)


def _set_data(number: int, host: str, report: SetReport) -> dict[str, Any]:
    return {CONF_NUMBER: number, CONF_HOST: host, CONF_SERIAL: report.serial, CONF_PRODUCT: report.product}


def _set_title(number: int, report: SetReport) -> str:
    info = model_info(report.product)
    return set_title(number, info.name if info else report.product)


def set_title(number: int, model: str, name: str | None = None) -> str:
    """Subentry title: the own name (or "Set n") and the model."""
    return f"{name or f'Set {number}'} · {model}"


def _placeholders(host: str, report: SetReport) -> dict[str, str]:
    info = model_info(report.product)
    capacity = set_capacity(report)
    return {
        "model": info.name if info else report.product,
        "serial": f"…{report.serial[-4:]}",
        "host": host,
        "capacity": f"{capacity.capacity_kwh:.2f}".replace(".", ","),
        "packs": str(len(report.packs)),
    }


class ZephyrConfigFlow(ConfigFlow, domain=DOMAIN):
    """Install ZEPHYR by adding the first set (by hand or via discovery)."""

    VERSION = 1
    MINOR_VERSION = 7

    def __init__(self) -> None:
        self._host: str | None = None
        self._report: SetReport | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry[Any]) -> ZephyrOptionsFlow:
        return ZephyrOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry[Any]) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_SET: SetSubentryFlow, SUBENTRY_APPLIANCE: ApplianceSubentryFlow}

    def _existing_entry(self) -> ConfigEntry[Any] | None:
        entries = self._async_current_entries(include_ignore=False)
        return entries[0] if entries else None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                report = await _probe(self.hass, host)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                return await self._async_finish(host, report)
        return self.async_show_form(step_id="user", data_schema=HOST_SCHEMA, errors=errors)

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        host = str(discovery_info.ip_address)
        try:
            report = await _probe(self.hass, host)
        except CannotConnect:
            return self.async_abort(reason="cannot_connect")

        entry = self._existing_entry()
        if entry is not None:
            for sub in _set_subentries(entry):
                if sub.data[CONF_SERIAL] == report.serial:
                    if sub.data[CONF_HOST] != host:
                        # Same set, new IP address (DHCP): follow it.
                        self.hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, CONF_HOST: host})
                    return self.async_abort(reason="already_configured")
            if _free_number(entry) is None:
                return self.async_abort(reason="max_sets")

        await self.async_set_unique_id(f"set_{report.serial}")
        self._abort_if_unique_id_configured()
        self._host, self._report = host, report
        self.context["title_placeholders"] = {"model": _placeholders(host, report)["model"]}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        assert self._host is not None and self._report is not None
        if user_input is not None:
            return await self._async_finish(self._host, self._report)
        return self.async_show_form(step_id="discovery_confirm", description_placeholders=_placeholders(self._host, self._report))

    async def _async_finish(self, host: str, report: SetReport) -> ConfigFlowResult:
        entry = self._existing_entry()
        if entry is None:
            await self.async_set_unique_id(DOMAIN, raise_on_progress=False)
            return self.async_create_entry(
                title="ZEPHYR",
                data={},
                subentries=[
                    ConfigSubentryData(
                        data=_set_data(1, host, report),
                        subentry_type=SUBENTRY_SET,
                        title=_set_title(1, report),
                        unique_id=report.serial,
                    )
                ],
            )
        if any(s.data[CONF_SERIAL] == report.serial for s in _set_subentries(entry)):
            return self.async_abort(reason="already_configured")
        number = _free_number(entry)
        if number is None:
            return self.async_abort(reason="max_sets")
        self.hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                data=_set_data(number, host, report),  # type: ignore[arg-type]
                subentry_type=SUBENTRY_SET,
                title=_set_title(number, report),
                unique_id=report.serial,
            ),
        )
        return self.async_abort(reason="set_added", description_placeholders={"number": str(number)})


class SetSubentryFlow(ConfigSubentryFlow):
    """Add another set to an existing installation."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        entry = self._get_entry()
        number = _free_number(entry)
        if number is None:
            return self.async_abort(reason="max_sets")
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                report = await _probe(self.hass, host)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                if any(s.data[CONF_SERIAL] == report.serial for s in _set_subentries(entry)):
                    return self.async_abort(reason="already_configured")
                return self.async_create_entry(
                    title=_set_title(number, report),
                    data=_set_data(number, host, report),
                    unique_id=report.serial,
                )
        return self.async_show_form(step_id="user", data_schema=HOST_SCHEMA, errors=errors)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Capacity by hand, for packs ZEPHYR does not recognise (0 = automatic)."""
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        if user_input is not None:
            value = float(user_input.get(CONF_CAPACITY_OVERRIDE) or 0)
            result = self.async_update_and_abort(entry, subentry, data_updates={CONF_CAPACITY_OVERRIDE: value or None})
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return result
        current = subentry.data.get(CONF_CAPACITY_OVERRIDE) or 0
        schema = vol.Schema(
            {
                vol.Optional(CONF_CAPACITY_OVERRIDE, default=current): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=60, step=0.01, unit_of_measurement="kWh", mode=selector.NumberSelectorMode.BOX)
                ),
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema)


def _appliance_details_schema(kind: str, data: dict[str, Any]) -> vol.Schema:
    from .core.appliances import PART_ORDER, parts_from_window

    dishwasher = kind == DISHWASHER
    parts = data.get(CONF_APPLIANCE_PARTS)
    if not parts:
        # Set up before 0.8.110 with a window from–until: the parts of the day it covered.
        parts = parts_from_window(data.get(CONF_APPLIANCE_FROM), data.get(CONF_APPLIANCE_UNTIL)) if data.get(CONF_APPLIANCE_UNTIL) else []
    if not parts:
        parts = ["evening", "night"] if dishwasher else ["morning", "afternoon", "evening"]
    dryer = kind.startswith("dryer")
    extra: dict[Any, Any] = (
        {vol.Optional(CONF_APPLIANCE_AFTER_WASH, default=bool(data.get(CONF_APPLIANCE_AFTER_WASH, False))): selector.BooleanSelector()}
        if dryer
        else {}
    )
    return vol.Schema(
        {
            vol.Optional(CONF_APPLIANCE_POWER, description={"suggested_value": data.get(CONF_APPLIANCE_POWER)}): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="power")
            ),
            vol.Optional(CONF_APPLIANCE_ENERGY, description={"suggested_value": data.get(CONF_APPLIANCE_ENERGY)}): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            # 29-11: parts of the day (several), instead of "window from" and "done by".
            vol.Required(CONF_APPLIANCE_PARTS, default=list(parts)): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(PART_ORDER), multiple=True, mode=selector.SelectSelectorMode.LIST, translation_key="appliance_parts"
                )
            ),
            **extra,
        }
    )


def plug_name(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """A name for people from a plug (OPDRACHT-naam-apparaten-wijzigen §2): the user's name of its
    device, the device's name, else the sensor's friendly name; never an entity id."""
    from .core.appliances import NAME_MAX, looks_like_entity_id

    if not entity_id:
        return None
    names: list[str | None] = []
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and entry.device_id:
        device = dr.async_get(hass).async_get(entry.device_id)
        if device is not None:
            names += [device.name_by_user, device.name]
    state = hass.states.get(entity_id)
    if state is not None:
        names.append(state.attributes.get("friendly_name"))
    for name in names:
        if isinstance(name, str) and name.strip() and not looks_like_entity_id(name):
            return name.strip()[:NAME_MAX]
    return None


def _appliance_names(entry: ConfigEntry[Any], skip: str | None = None) -> list[str]:
    return [
        str(s.data.get(CONF_APPLIANCE_NAME) or s.title)
        for s in entry.subentries.values()
        if s.subentry_type == SUBENTRY_APPLIANCE and s.subentry_id != skip
    ]


class ApplianceSubentryFlow(ConfigSubentryFlow):
    """A planned appliance (B36): dishwasher, washing machine, dryer, ..."""

    def __init__(self) -> None:
        self._base: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if user_input is not None:
            self._base = {
                CONF_APPLIANCE_NAME: (user_input.get(CONF_APPLIANCE_NAME) or "").strip(),
                CONF_APPLIANCE_KIND: user_input[CONF_APPLIANCE_KIND],
            }
            return await self.async_step_details()
        schema = vol.Schema(
            {
                # Empty: the name of the plug chosen in the next step (OPDRACHT-naam-apparaten-wijzigen §2).
                vol.Optional(CONF_APPLIANCE_NAME): selector.TextSelector(),
                vol.Required(CONF_APPLIANCE_KIND, default=WASHER): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=list(APPLIANCE_KINDS), translation_key="appliance_kind")
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_details(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        kind = self._base[CONF_APPLIANCE_KIND]
        if user_input is not None:
            from .core.appliances import KIND_NAMES, NAME_MAX, looks_like_entity_id, unique_name

            data = {**self._base, **{k: v for k, v in user_input.items() if v not in (None, "")}}
            entry = self._get_entry()
            name = str(data.get(CONF_APPLIANCE_NAME) or "")
            if not name or looks_like_entity_id(name):
                # Never an entity id as the name: the plug's name, else the kind.
                labels = KIND_NAMES["nl" if self.hass.config.language.startswith("nl") else "en"]
                name = plug_name(self.hass, data.get(CONF_APPLIANCE_POWER)) or labels.get(kind, labels["other"])
            name = unique_name(name[:NAME_MAX], _appliance_names(entry))
            data[CONF_APPLIANCE_NAME] = name
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_create_entry(title=name, data=data)
        return self.async_show_form(step_id="details", data_schema=_appliance_details_schema(kind, {}))

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        entry = self._get_entry()
        subentry = self._get_reconfigure_subentry()
        kind = subentry.data.get(CONF_APPLIANCE_KIND, OTHER_APPLIANCE)
        current = str(subentry.data.get(CONF_APPLIANCE_NAME) or subentry.title)
        errors: dict[str, str] = {}
        if user_input is not None:
            from .core.appliances import name_error

            # OPDRACHT-naam-apparaten-wijzigen §1: the name can be changed here too.
            name = str(user_input.get(CONF_APPLIANCE_NAME, current) or "").strip()
            error = name_error(name, _appliance_names(entry, skip=subentry.subentry_id))
            if error is not None:
                errors[CONF_APPLIANCE_NAME] = error
            else:
                details = {k: v for k, v in user_input.items() if k != CONF_APPLIANCE_NAME and v not in (None, "")}
                data = {CONF_APPLIANCE_NAME: name, CONF_APPLIANCE_KIND: kind, **details}
                result = self.async_update_and_abort(entry, subentry, data=data, title=name)
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return result
        schema = vol.Schema(
            {
                vol.Required(CONF_APPLIANCE_NAME, default=current): selector.TextSelector(),
                **_appliance_details_schema(kind, dict(subentry.data)).schema,
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)


P1_HINTS = ("p1", "power_consumption", "net_power", "grid_power", "electricity_meter", "homewizard")
P1_PLATFORMS = ("dsmr", "dsmr_reader", "p1_monitor", "homewizard", "slimmelezer")
"""Integrations of smart-meter readers; HomeWizard only for its P1 meter (not its plugs)."""
SOLAR_PLATFORMS = (
    "solaredge",
    "solaredge_modbus",
    "solaredge_modbus_multi",
    "enphase_envoy",
    "fronius",
    "sma",
    "growatt_server",
    "huawei_solar",
    "goodwe",
    "solax",
    "sungrow",
    "solarman",
    "foxess",
    "apsystems",
    "hoymiles",
    "opendtu",
)
"""Inverter integrations: their production counter is a good solar counter."""
_PHASE = ("phase", "_l1", "_l2", "_l3")


def _platform_and_model(hass: HomeAssistant, entity_id: str) -> tuple[str | None, str]:
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None:
        return None, ""
    model = ""
    if entry.device_id:
        device = dr.async_get(hass).async_get(entry.device_id)
        model = f"{device.manufacturer or ''} {device.model or ''}" if device is not None else ""
    return entry.platform, model


def _is_meter_reader(hass: HomeAssistant, entity_id: str) -> bool:
    platform, model = _platform_and_model(hass, entity_id)
    if platform not in P1_PLATFORMS:
        return False
    return platform != "homewizard" or "p1" in model.lower()


def suggest_p1_entity(hass: HomeAssistant) -> str | None:
    """Best guess for the P1 power sensor: a meter reader's total power, else a name like a grid meter."""
    candidates: list[tuple[int, str]] = []
    for state in hass.states.async_all("sensor"):
        if state.attributes.get("device_class") != SensorDeviceClass.POWER or state.entity_id.startswith("sensor.zephyr_"):
            continue
        name = state.entity_id.lower()
        score = sum(10 - i for i, hint in enumerate(P1_HINTS) if hint in name)
        if _is_meter_reader(hass, state.entity_id) and not any(p in name for p in _PHASE):
            # By integration: also a meter whose sensor has another name. A net (signed) total first.
            score += 50 + (5 if "production" not in name and "produced" not in name and "export" not in name else 0)
        if score:
            candidates.append((score, state.entity_id))
    return max(candidates)[1] if candidates else None


def suggest_p1_pair(hass: HomeAssistant) -> tuple[str | None, str | None]:
    """Import and export power sensors of a smart meter (as the DSMR integration names them)."""
    imports: list[str] = []
    exports: list[str] = []
    for state in hass.states.async_all("sensor"):
        if state.attributes.get("device_class") != SensorDeviceClass.POWER or state.entity_id.startswith("sensor.zephyr_"):
            continue
        name = state.entity_id.lower()
        if name.endswith("power_consumption") and "phase" not in name:
            imports.append(state.entity_id)
        elif name.endswith("power_production") and "phase" not in name:
            exports.append(state.entity_id)
    for imp in sorted(imports):
        prefix = imp.removesuffix("power_consumption")
        if f"{prefix}power_production" in exports:
            return imp, f"{prefix}power_production"
    # A single-phase connection: the meter may only offer the per-phase sensors (…_phase_1),
    # which then equal the total. Not when there are other phases (the total would be wrong).
    power = [st.entity_id for st in hass.states.async_all("sensor") if st.attributes.get("device_class") == SensorDeviceClass.POWER]
    if not any(e.endswith(("phase_2", "phase_3", "_l2", "_l3")) for e in power):
        for imp in sorted(e for e in power if e.endswith("power_consumed_phase_1")):
            exp = imp.replace("power_consumed_phase_1", "power_produced_phase_1")
            if exp in power:
                return imp, exp
    return None, None


def suggest_price(hass: HomeAssistant) -> str | None:
    """A Nord Pool price sensor: the HACS one (``raw_today``), else the current price of HA's own Nord Pool."""
    hacs = next(
        (st.entity_id for st in sorted(hass.states.async_all("sensor"), key=lambda st: st.entity_id) if "raw_today" in st.attributes),
        None,
    )
    if hacs is not None:
        return hacs
    registry = er.async_get(hass)
    return next(
        (
            e.entity_id
            for e in sorted(registry.entities.values(), key=lambda e: e.entity_id)
            if e.platform == "nordpool" and e.domain == "sensor" and (e.unique_id or "").endswith("-current_price")
        ),
        None,
    )


def suggest_workday(hass: HomeAssistant) -> str | None:
    """The binary sensor of the Workday integration, if there is one."""
    registry = er.async_get(hass)
    return next(
        (
            e.entity_id
            for e in sorted(registry.entities.values(), key=lambda e: e.entity_id)
            if e.platform == "workday" and e.domain == "binary_sensor"
        ),
        None,
    )


def suggest_solar(hass: HomeAssistant) -> tuple[str | None, str | None]:
    """A day-ahead forecast sensor with half-hour detail (Solcast) and a solar production counter."""
    from .solar_recorder import SOLCAST_PLATFORM, solcast_day

    registry = er.async_get(hass)
    # Solcast's tomorrow sensor by the registry, whatever the language of its entity id.
    forecast = next(
        (
            e.entity_id
            for e in sorted(registry.entities.values(), key=lambda e: e.entity_id)
            if e.platform == SOLCAST_PLATFORM and e.domain == "sensor" and solcast_day(e) == 1 and e.disabled_by is None
        ),
        None,
    ) or next(
        (
            st.entity_id
            for st in sorted(hass.states.async_all("sensor"), key=lambda st: st.entity_id)
            if st.entity_id.endswith("forecast_tomorrow") and "detailedForecast" in st.attributes
        ),
        None,
    )
    energy = None
    for st in sorted(hass.states.async_all("sensor"), key=lambda st: st.entity_id):
        name = st.entity_id.lower()
        if st.attributes.get("device_class") != SensorDeviceClass.ENERGY or st.entity_id.startswith("sensor.zephyr_"):
            continue
        if st.attributes.get("state_class") != "total_increasing":
            continue
        if "forecast" in name:
            continue
        platform, _model = _platform_and_model(hass, st.entity_id)
        if platform in SOLAR_PLATFORMS:
            return forecast, st.entity_id  # an inverter's counter wins over a name
        if energy is None and any(word in name for word in ("solaredge", "solar", "pv", "inverter", "omvormer")):
            energy = st.entity_id
    return forecast, energy


def suggest_meter_counters(hass: HomeAssistant) -> tuple[list[str], list[str]]:
    """The smart meter's energy counters per tariff (DSMR: ``…energy_consumed_tariff_1/2``, ``…energy_produced_tariff_1/2``)."""
    names = sorted(st.entity_id for st in hass.states.async_all("sensor") if st.attributes.get("device_class") == SensorDeviceClass.ENERGY)
    imports = [n for n in names if "energy_consumed_tariff_" in n or "energy_import_tariff_" in n]
    exports = [n for n in names if "energy_produced_tariff_" in n or "energy_export_tariff_" in n]
    if imports and exports:
        return imports, exports
    # A meter reader with one total counter per direction (no tariffs), by integration.
    readers = [n for n in names if _is_meter_reader(hass, n) and not any(p in n for p in _PHASE)]
    imports = [n for n in readers if any(w in n for w in ("import", "consum", "delivered_to_client"))]
    exports = [n for n in readers if any(w in n for w in ("export", "produc", "delivered_by_client"))]
    return (imports[:1], exports[:1]) if imports and exports else ([], [])


def _energy_sensors() -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.ENERGY, multiple=True))


def _power_sensor() -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.POWER))


_REGION_LABELS: dict[str, tuple[str, str]] = {
    "VL": ("Flanders", "Vlaanderen"),
    "WAL": ("Wallonia", "Wallonië"),
    "BRU": ("Brussels", "Brussel"),
}


def _region_choices(language: str) -> list[selector.SelectOptionDict]:
    """The Belgian regions with a label in the language of HA (option keys must be lowercase for a
    translation; the stored values stay VL, WAL and BRU)."""
    nl = language.startswith("nl")
    return [selector.SelectOptionDict(value=r, label=_REGION_LABELS[r][1 if nl else 0]) for r in TARIFF_REGIONS]


async def supplier_choices(hass: HomeAssistant, entry: ConfigEntry[Any]) -> list[selector.SelectOptionDict]:
    """Own margins plus the suppliers of the central tariff table (B28, P4: no block on unverified values)."""
    from .core.tariff_table import parse_table
    from .tariff_provider import load_shipped

    runtime = getattr(entry, "runtime_data", None)
    provider = getattr(runtime, "tariffs", None)
    table = provider.table if provider is not None else None
    if table is None:
        shipped = await hass.async_add_executor_job(load_shipped)
        table = parse_table(shipped) if shipped is not None else None
    own = "Eigen tarieven (hieronder)" if hass.config.language.startswith("nl") else "Own tariffs (below)"
    fixed = (
        "Vast of variabel contract (eigen bedragen)"
        if hass.config.language.startswith("nl")
        else "Fixed or variable contract (own amounts)"
    )
    choices = [selector.SelectOptionDict(value=TARIFF_OWN, label=own), selector.SelectOptionDict(value=TARIFF_FIXED, label=fixed)]
    if table is not None:
        choices += [selector.SelectOptionDict(value=c["value"], label=f"{c['label']} ({c['country']})") for c in table.supplier_choices()]
    return choices


def preferred_set_choices(entry: ConfigEntry[Any]) -> list[selector.SelectOptionDict]:
    """*Preferred set* (OPDRACHT-verdeler-voorkeursset): the sets by number and model."""
    runtime = getattr(entry, "runtime_data", None)
    coordinators = getattr(runtime, "coordinators", {}) or {}
    labels = {str(c.number): f"Set {c.number} · {c.model_name}" for c in coordinators.values()}
    stored = str(entry.options.get(CONF_PREFERRED_SET) or "")
    if stored.isdigit():
        labels.setdefault(stored, f"Set {stored}")
    return [selector.SelectOptionDict(value=n, label=labels[n]) for n in sorted(labels, key=int)]


async def grid_area_choices(hass: HomeAssistant, entry: ConfigEntry[Any]) -> list[selector.SelectOptionDict]:
    """Belgian grid areas of the tariff table (OPDRACHT-tarieven-land-netgebied)."""
    from .core.tariff_table import parse_table
    from .tariff_provider import load_shipped

    runtime = getattr(entry, "runtime_data", None)
    provider = getattr(runtime, "tariffs", None)
    table = provider.table if provider is not None else None
    if table is None:
        shipped = await hass.async_add_executor_job(load_shipped)
        table = parse_table(shipped) if shipped is not None else None
    if table is None:
        return []
    return [
        selector.SelectOptionDict(value=a["value"], label=f"{a['label']} ({region})")
        for region, areas in table.grid_areas().items()
        for a in areas
    ]


class ZephyrOptionsFlow(OptionsFlow):
    """Sources and battery limits."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        # The ranges (min 5-50 %, max 70-100 %) keep the minimum below the maximum.
        errors: dict[str, str] = {}
        if user_input is not None:
            pair_given = bool(user_input.get(CONF_P1_IMPORT) and user_input.get(CONF_P1_EXPORT))
            if user_input.get(CONF_P1_SOURCE) != P1_SOURCE_PAIR and not user_input.get(CONF_P1_ENTITY) and pair_given:
                # Only the pair was filled in: that is clearly the choice.
                user_input[CONF_P1_SOURCE] = P1_SOURCE_PAIR
            if user_input.get(CONF_P1_SOURCE) == P1_SOURCE_PAIR:
                if not pair_given:
                    errors["base"] = "p1_pair_incomplete"
                elif user_input[CONF_P1_IMPORT] == user_input[CONF_P1_EXPORT]:
                    errors["base"] = "p1_pair_same"
            elif not user_input.get(CONF_P1_ENTITY):
                errors["base"] = "p1_missing"
            if not errors and user_input.get(CONF_EXCLUDED_CLIMATE) and not user_input.get(CONF_EXCLUDED_ENERGY):
                errors["base"] = "excluded_needs_counter"
            if not errors:
                data = {**self.config_entry.options, **user_input}
                for key in (
                    CONF_P1_ENTITY,
                    CONF_P1_IMPORT,
                    CONF_P1_EXPORT,
                    *CONF_P1_PHASE,
                    *CONF_P1_PHASE_EXPORT,
                    *CONF_P1_CURRENT,
                    *CONF_P1_VOLTAGE,
                    CONF_SOLAR_FORECAST,
                    CONF_SOLAR_ENERGY,
                    CONF_SOLAR_POWER,
                    CONF_SOLAR_SHED,
                    CONF_EXCLUDED_ENERGY,
                    CONF_EXCLUDED_CLIMATE,
                    CONF_WORKDAY_ENTITY,
                    CONF_PRICE_ENTITY,
                    CONF_COST_IMPORT_COUNTERS,
                    CONF_COST_EXPORT_COUNTERS,
                    CONF_PREFERRED_SET,
                ):
                    if not user_input.get(key):
                        data.pop(key, None)
                for key in (
                    CONF_MIN_POWER_DELIVER,
                    CONF_MIN_POWER_CHARGE,
                    CONF_MAX_CHARGE_POWER,
                    CONF_MAX_DELIVER_POWER,
                    CONF_MAX_GRID_IMPORT,
                    CONF_GROUP_FUSE,
                    CONF_MAIN_FUSE,
                    CONF_TARIFF_FIXED_MONTH,
                    CONF_TARIFF_ADVANCE_MONTH,
                    CONF_TARIFF_FIXED_SUPPLY,
                    CONF_TARIFF_FIXED_SUPPLY_OFFPEAK,
                    CONF_TARIFF_FIXED_FEED_IN,
                    CONF_TARIFF_FIXED_FEED_IN_COST,
                    CONF_TARIFF_MARKUP_IMPORT,
                    CONF_TARIFF_MARKUP_EXPORT,
                    CONF_TARIFF_MARKUP_EXPORT_IN_SALDO,
                ):
                    if user_input.get(key) is None:
                        data.pop(key, None)
                return self.async_create_entry(data=data)
        options = dict(self.config_entry.options)
        if user_input is not None:
            options.update(user_input)
        single = options.get(CONF_P1_ENTITY) or suggest_p1_entity(self.hass)
        pair_import, pair_export = suggest_p1_pair(self.hass)
        solar_forecast, solar_energy = suggest_solar(self.hass)
        price = options.get(CONF_PRICE_ENTITY) or suggest_price(self.hass)
        # Without an earlier choice, prefer the DSMR pair when it exists: it reports every telegram.
        default_source = P1_SOURCE_PAIR if pair_import and pair_export and not options.get(CONF_P1_ENTITY) else P1_SOURCE_SINGLE
        source = options.get(CONF_P1_SOURCE, default_source)
        defaults = Settings()
        counters_import, counters_export = suggest_meter_counters(self.hass)
        suppliers = await supplier_choices(self.hass, self.config_entry)
        areas = await grid_area_choices(self.hass, self.config_entry)
        supplier = options.get(CONF_TARIFF_SUPPLIER, TARIFF_OWN)
        if supplier not in {c["value"] for c in suppliers}:
            supplier = TARIFF_OWN
        phase_fields: dict[Any, Any] = {
            vol.Optional(key, description={"suggested_value": options.get(key)}): _power_sensor()
            for key in (*CONF_P1_PHASE, *CONF_P1_PHASE_EXPORT)
        }
        # OPDRACHT-max-vermogen-en-netgrens B: the grid guard.
        phase_fields |= {
            vol.Optional(key, description={"suggested_value": options.get(key)}): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class=device_class)
            )
            for keys, device_class in ((CONF_P1_CURRENT, SensorDeviceClass.CURRENT), (CONF_P1_VOLTAGE, SensorDeviceClass.VOLTAGE))
            for key in keys
        }
        phase_fields |= {
            vol.Optional(CONF_MAIN_FUSE, description={"suggested_value": options.get(CONF_MAIN_FUSE)}): _box(6, 100, 1, "A"),
            vol.Required(CONF_FUSE_MARGIN, default=options.get(CONF_FUSE_MARGIN, defaults.fuse_margin)): _box(50, 100, 1, "%"),
            vol.Optional(CONF_MAX_GRID_IMPORT, description={"suggested_value": options.get(CONF_MAX_GRID_IMPORT)}): _box(
                1000, 50000, 10, "W"
            ),
            vol.Optional(CONF_GROUP_FUSE, description={"suggested_value": options.get(CONF_GROUP_FUSE)}): _box(6, 63, 1, "A"),
        }
        phases = options.get(CONF_GRID_PHASES) or (
            GRID_PHASES_THREE if any(options.get(k) for k in (*CONF_P1_PHASE, *CONF_P1_PHASE_EXPORT)) else GRID_PHASES_ONE
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_P1_SOURCE, default=source): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=[P1_SOURCE_SINGLE, P1_SOURCE_PAIR], translation_key="p1_source")
                ),
                vol.Required(CONF_GRID_PHASES, default=phases): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=[GRID_PHASES_ONE, GRID_PHASES_THREE], translation_key="grid_phases")
                ),
                vol.Optional(CONF_P1_ENTITY, description={"suggested_value": single}): _power_sensor(),
                vol.Optional(CONF_P1_IMPORT, description={"suggested_value": options.get(CONF_P1_IMPORT) or pair_import}): _power_sensor(),
                vol.Optional(CONF_P1_EXPORT, description={"suggested_value": options.get(CONF_P1_EXPORT) or pair_export}): _power_sensor(),
                **phase_fields,
                vol.Required(CONF_TARGET_GRID_DELIVER, default=options.get(CONF_TARGET_GRID_DELIVER, defaults.target_grid_deliver)): _box(
                    -200, 200, 1, "W"
                ),
                vol.Required(CONF_TARGET_GRID_CHARGE, default=options.get(CONF_TARGET_GRID_CHARGE, defaults.target_grid_charge)): _box(
                    -500, 100, 1, "W"
                ),
                vol.Optional(
                    CONF_SOLAR_FORECAST, description={"suggested_value": options.get(CONF_SOLAR_FORECAST) or solar_forecast}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
                vol.Optional(
                    CONF_SOLAR_ENERGY,
                    description={"suggested_value": options.get(CONF_SOLAR_ENERGY) or ([solar_energy] if solar_energy else None)},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.ENERGY, multiple=True)
                ),
                vol.Optional(CONF_SOLAR_POWER, description={"suggested_value": options.get(CONF_SOLAR_POWER)}): (
                    selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.POWER, multiple=True)
                    )
                ),
                vol.Optional(CONF_SOLAR_SHED, description={"suggested_value": options.get(CONF_SOLAR_SHED)}): (
                    selector.EntitySelector(
                        selector.EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.POWER, multiple=True)
                    )
                ),
                vol.Optional(CONF_EXCLUDED_ENERGY, description={"suggested_value": options.get(CONF_EXCLUDED_ENERGY)}): (
                    selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class=SensorDeviceClass.ENERGY))
                ),
                vol.Optional(CONF_EXCLUDED_CLIMATE, description={"suggested_value": options.get(CONF_EXCLUDED_CLIMATE)}): (
                    selector.EntitySelector(selector.EntitySelectorConfig(domain="climate"))
                ),
                vol.Optional(
                    CONF_EXCLUDED_MODES, default=options.get(CONF_EXCLUDED_MODES, DEFAULT_EXCLUDED_MODES)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=HVAC_MODE_CHOICES, multiple=True, translation_key="hvac_modes")
                ),
                vol.Required(CONF_MIN_SOC, default=options.get(CONF_MIN_SOC, defaults.min_soc)): _percent(5, 50),
                vol.Required(CONF_MAX_SOC, default=options.get(CONF_MAX_SOC, defaults.max_soc)): _percent(70, 100),
                **{
                    vol.Optional(key, description={"suggested_value": options.get(key)}): _box(0, 10000, 10, "W")
                    for key in (CONF_MAX_CHARGE_POWER, CONF_MAX_DELIVER_POWER)
                },
                vol.Optional(CONF_PREFERRED_SET, description={"suggested_value": options.get(CONF_PREFERRED_SET)}): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=preferred_set_choices(self.config_entry), mode=selector.SelectSelectorMode.DROPDOWN
                    )
                ),
                vol.Required(CONF_SWAP_KWH, default=options.get(CONF_SWAP_KWH, defaults.swap_kwh)): _box(0, 5, 0.1, "kWh"),
                vol.Required(CONF_ALL_SETS_ACTIVE, default=options.get(CONF_ALL_SETS_ACTIVE, False)): bool,
                vol.Required(CONF_EQUAL_POWER, default=options.get(CONF_EQUAL_POWER, False)): bool,
                **{
                    vol.Optional(key, description={"suggested_value": options.get(key)}): _box(20, 300, 5, "W")
                    for key in (CONF_MIN_POWER_DELIVER, CONF_MIN_POWER_CHARGE)
                },
                vol.Required(
                    CONF_MIN_POWER_RESTART_MARGIN, default=options.get(CONF_MIN_POWER_RESTART_MARGIN, DEFAULT_MIN_POWER_RESTART_MARGIN)
                ): _box(0, 200, 5, "W"),
                vol.Required(CONF_SOLAR_START_POWER, default=options.get(CONF_SOLAR_START_POWER, defaults.solar_start_power)): _box(
                    0, 1000, 10, "W"
                ),
                vol.Required(CONF_SOLAR_START_WINDOW, default=options.get(CONF_SOLAR_START_WINDOW, defaults.solar_start_window)): _box(
                    0, 300, 5, "s"
                ),
                vol.Required(CONF_SOLAR_STOP_DELAY, default=options.get(CONF_SOLAR_STOP_DELAY, defaults.solar_stop_delay)): _box(
                    0, 300, 5, "s"
                ),
                vol.Required(CONF_SOLAR_MIN_ON, default=options.get(CONF_SOLAR_MIN_ON, round(defaults.solar_min_on / 60))): _box(
                    0, 30, 1, "min"
                ),
                vol.Optional(CONF_PRICE_ENTITY, description={"suggested_value": price}): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                ),
                vol.Required(CONF_PRICE_ALL_IN, default=options.get(CONF_PRICE_ALL_IN, False)): bool,
                vol.Optional(
                    CONF_TARIFF_COUNTRY, description={"suggested_value": options.get(CONF_TARIFF_COUNTRY)}
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=list(TARIFF_COUNTRIES), mode=selector.SelectSelectorMode.LIST)
                ),
                vol.Optional(CONF_TARIFF_REGION, description={"suggested_value": options.get(CONF_TARIFF_REGION)}): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=_region_choices(self.hass.config.language))
                ),
                vol.Optional(
                    CONF_TARIFF_GRID_AREA, description={"suggested_value": options.get(CONF_TARIFF_GRID_AREA)}
                ): selector.SelectSelector(selector.SelectSelectorConfig(options=areas, mode=selector.SelectSelectorMode.DROPDOWN)),
                vol.Required(CONF_TARIFF_SUPPLIER, default=supplier): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=suppliers, mode=selector.SelectSelectorMode.DROPDOWN)
                ),
                vol.Required(CONF_PEAK_SHAVING, default=options.get(CONF_PEAK_SHAVING, False)): bool,
                vol.Optional(CONF_PEAK_TARGET, description={"suggested_value": options.get(CONF_PEAK_TARGET)}): _box(2.5, 25, 0.1, "kW"),
                vol.Optional(CONF_PEAK_RESERVE, description={"suggested_value": options.get(CONF_PEAK_RESERVE)}): _box(0, 20, 0.1, "kWh"),
                vol.Optional(
                    CONF_PEAK_MONTH_ENTITY, description={"suggested_value": options.get(CONF_PEAK_MONTH_ENTITY)}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="power")),
                **{
                    vol.Optional(key, description={"suggested_value": options.get(key)}): _box(-1, 1, "any", "€/kWh")
                    for key in (CONF_TARIFF_MARKUP_IMPORT, CONF_TARIFF_MARKUP_EXPORT, CONF_TARIFF_MARKUP_EXPORT_IN_SALDO)
                },
                vol.Optional(CONF_TARIFF_CERTIFICATES, description={"suggested_value": options.get(CONF_TARIFF_CERTIFICATES)}): _box(
                    0, 0.2, "any", "€/kWh"
                ),
                vol.Optional(CONF_TARIFF_FIXED_SUPPLY, description={"suggested_value": options.get(CONF_TARIFF_FIXED_SUPPLY)}): _box(
                    0, 2, "any", "€/kWh"
                ),
                vol.Optional(
                    CONF_TARIFF_FIXED_SUPPLY_OFFPEAK, description={"suggested_value": options.get(CONF_TARIFF_FIXED_SUPPLY_OFFPEAK)}
                ): _box(0, 2, "any", "€/kWh"),
                vol.Required(CONF_TARIFF_OFFPEAK_FROM, default=options.get(CONF_TARIFF_OFFPEAK_FROM, "23")): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=list(OFFPEAK_FROM), translation_key="offpeak_from")
                ),
                vol.Optional(CONF_TARIFF_FIXED_FEED_IN, description={"suggested_value": options.get(CONF_TARIFF_FIXED_FEED_IN)}): _box(
                    -1, 2, "any", "€/kWh"
                ),
                vol.Optional(
                    CONF_TARIFF_FIXED_FEED_IN_COST, description={"suggested_value": options.get(CONF_TARIFF_FIXED_FEED_IN_COST)}
                ): _box(0, 1, "any", "€/kWh"),
                vol.Optional(CONF_TARIFF_FIXED_MONTH, description={"suggested_value": options.get(CONF_TARIFF_FIXED_MONTH)}): _box(
                    -200, 500, 0.01, "€"
                ),
                vol.Optional(CONF_TARIFF_ADVANCE_MONTH, description={"suggested_value": options.get(CONF_TARIFF_ADVANCE_MONTH)}): _box(
                    0, 2000, 0.01, "€"
                ),
                vol.Optional(
                    CONF_COST_IMPORT_COUNTERS, description={"suggested_value": options.get(CONF_COST_IMPORT_COUNTERS) or counters_import}
                ): _energy_sensors(),
                vol.Optional(
                    CONF_COST_EXPORT_COUNTERS, description={"suggested_value": options.get(CONF_COST_EXPORT_COUNTERS) or counters_export}
                ): _energy_sensors(),
                vol.Required(CONF_PLAN_WEAR_COST, default=options.get(CONF_PLAN_WEAR_COST, DEFAULT_PLAN_WEAR_COST)): _box(
                    0, 0.5, 0.001, "€/kWh"
                ),
                vol.Required(
                    CONF_PLAN_GRID_CHARGE_COST, default=options.get(CONF_PLAN_GRID_CHARGE_COST, DEFAULT_PLAN_GRID_CHARGE_COST)
                ): _box(0, 0.5, 0.001, "€/kWh"),
                vol.Required(
                    CONF_PLAN_CHARGE_START_COST, default=options.get(CONF_PLAN_CHARGE_START_COST, DEFAULT_PLAN_CHARGE_START_COST)
                ): _box(0, 1, 0.001, "€"),
                vol.Required(CONF_PLAN_ALLOW_EXPORT, default=options.get(CONF_PLAN_ALLOW_EXPORT, False)): bool,
                vol.Required(CONF_PLAN_LOAD_MARGIN, default=options.get(CONF_PLAN_LOAD_MARGIN, 0)): _percent(0, 50),
                vol.Required(CONF_PLAN_BUFFER, default=options.get(CONF_PLAN_BUFFER, 0)): _percent(0, 50),
                vol.Required(CONF_PLAN_BUFFER_RELEASE, default=options.get(CONF_PLAN_BUFFER_RELEASE, DEFAULT_PLAN_BUFFER_RELEASE)): vol.All(
                    vol.Coerce(float), vol.Range(min=0, max=24)
                ),
                vol.Required(CONF_CALIBRATION_DAYS, default=options.get(CONF_CALIBRATION_DAYS, 21)): _box(0, 90, 1, "d"),
                vol.Optional(CONF_PRICE_FORECAST_ENTITY, description={"suggested_value": options.get(CONF_PRICE_FORECAST_ENTITY)}): (
                    selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
                ),
                vol.Required(
                    CONF_PRICE_FORECAST_MODE, default=options.get(CONF_PRICE_FORECAST_MODE, "indicative")
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=["off", "indicative", "use"], translation_key="price_forecast_mode")
                ),
                vol.Required(CONF_PRICE_FORECAST_DAYS, default=options.get(CONF_PRICE_FORECAST_DAYS, 1)): _box(0, 2, 1, "d"),
                vol.Required(CONF_PRICE_FORECAST_VALUE, default=options.get(CONF_PRICE_FORECAST_VALUE, "low")): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=["low", "mid"], translation_key="price_forecast_value")
                ),
                vol.Required(CONF_PRICE_FORECAST_ANCHOR, default=options.get(CONF_PRICE_FORECAST_ANCHOR, False)): bool,
                vol.Required(CONF_PRICE_FORECAST_EPEX, default=options.get(CONF_PRICE_FORECAST_EPEX, False)): bool,
                vol.Optional(
                    CONF_WORKDAY_ENTITY, description={"suggested_value": options.get(CONF_WORKDAY_ENTITY) or suggest_workday(self.hass)}
                ): (selector.EntitySelector(selector.EntitySelectorConfig(domain="binary_sensor", integration="workday"))),
                vol.Required(CONF_CURTAIL_MODE, default=options.get(CONF_CURTAIL_MODE, CURTAIL_OFF)): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=list(CURTAIL_MODES), translation_key="curtail_mode")
                ),
                vol.Required(CONF_CURTAIL_SWITCH_OFF, default=options.get(CONF_CURTAIL_SWITCH_OFF, False)): bool,
                vol.Required(CONF_CURTAIL_IN_SHADOW, default=options.get(CONF_CURTAIL_IN_SHADOW, False)): bool,
                vol.Required(CONF_VACATION_AWAY, default=options.get(CONF_VACATION_AWAY, False)): bool,
                vol.Required(CONF_LIVE_OFF_AFTER_RESTART, default=options.get(CONF_LIVE_OFF_AFTER_RESTART, False)): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)


def _box(low: float, high: float, step: float | Literal["any"], unit: str) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(min=low, max=high, step=step, unit_of_measurement=unit, mode=selector.NumberSelectorMode.BOX)
    )


def _percent(low: int, high: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(min=low, max=high, step=1, unit_of_measurement="%", mode=selector.NumberSelectorMode.BOX)
    )
