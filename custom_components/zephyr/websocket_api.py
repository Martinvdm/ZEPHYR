"""Websocket commands for the panel (SPEC-ui §3).

UI-1: ``zephyr/subscribe`` sends a snapshot of *now* and then an update at
most every 2 s while something changes. Units are SI and times ISO (UTC); the
panel formats them. Sign convention: battery + = charging, grid + = import.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any, Final

import voluptuous as vol
from homeassistant.components.websocket_api import async_register_command
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import async_response, require_admin, websocket_command
from homeassistant.components.websocket_api.messages import event_message
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CAPACITY_OVERRIDE,
    CONF_EXCLUDED_MODES,
    CONF_PLAN_BUFFER,
    CONF_PREFERRED_SET,
    CONF_SET_CYCLES_BEFORE,
    CONF_SET_GROUP,
    CONF_SET_MAX_CHARGE,
    CONF_SET_MAX_DELIVER,
    CONF_SET_MIN_SOC,
    CONF_SET_NAME,
    CONF_SET_PHASE,
    CONF_SET_USE,
    CONF_SOLAR_ENERGY,
    CONF_TARIFF_ADVANCE_MONTH,
    DEFAULT_EXCLUDED_MODES,
    DOMAIN,
    HVAC_MODE_CHOICES,
    PHASES,
    SET_NAME_MAX,
)
from .core.device_table import pack_info
from .core.engine import mode_options
from .core.forecast_plan import ACTION_KEYS, PlanOutcome, reason
from .core.packs import PackHistory, cell_delta_mv, cell_status, judged
from .core.plan_view import past_action
from .prices import price_state
from .solar_counters import looks_daily, solar_counter_entities

if TYPE_CHECKING:
    from . import ZephyrConfigEntry
    from .control import ZephyrControl

THROTTLE_S: Final = 2.0


@callback
def async_setup(hass: HomeAssistant) -> None:
    async_register_command(hass, ws_subscribe)
    async_register_command(hass, ws_plan)
    async_register_command(hass, ws_sets_update)
    async_register_command(hass, ws_price_sources)
    async_register_command(hass, ws_price_forecast)
    async_register_command(hass, ws_sets)
    async_register_command(hass, ws_sets_offgrid)
    async_register_command(hass, ws_battery_days)
    async_register_command(hass, ws_peak)
    async_register_command(hass, ws_settings_get)
    async_register_command(hass, ws_settings_set)
    async_register_command(hass, ws_events)
    async_register_command(hass, ws_savings)
    async_register_command(hass, ws_plan_check)
    async_register_command(hass, ws_savings_backfill)
    async_register_command(hass, ws_stroom)
    async_register_command(hass, ws_house_layout)
    async_register_command(hass, ws_house_picture)
    async_register_command(hass, ws_house_picture_upload)
    async_register_command(hass, ws_house_picture_delete)
    async_register_command(hass, ws_appliances_update)
    async_register_command(hass, ws_appliances_remove)
    async_register_command(hass, ws_appliances)
    async_register_command(hass, ws_appliances_plan)
    async_register_command(hass, ws_appliances_clear)
    async_register_command(hass, ws_costs_csv)
    async_register_command(hass, ws_aircos_update)
    async_register_command(hass, ws_curtail_inverters_update)
    async_register_command(hass, ws_self_use)
    async_register_command(hass, ws_self_use_start)
    async_register_command(hass, ws_self_use_stop)
    async_register_command(hass, ws_small_power)
    async_register_command(hass, ws_small_power_start)
    async_register_command(hass, ws_small_power_stop)


def _entry(hass: HomeAssistant) -> ZephyrConfigEntry | None:
    entries = [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if e.runtime_data.control is not None]
    return entries[0] if entries else None


def _iso(moment: datetime | None) -> str | None:
    return None if moment is None else dt_util.as_utc(moment).isoformat()


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _plan(hass: HomeAssistant, outcome: PlanOutcome) -> dict[str, Any]:
    tz = dt_util.get_default_time_zone()
    data: dict[str, Any] = {
        "state": str(outcome.state),
        "action": ACTION_KEYS[outcome.action],
        "reason": {"nl": reason(outcome, "nl", tz), "en": reason(outcome, "en", tz)},
        "calculated_at": _iso(outcome.calculated_at),
        "no_prices_since": _iso(outcome.no_prices_since),
        "price_now": None,
        "next": None,
    }
    if outcome.slots:
        first = outcome.slots[0]
        data["price_now"] = {"import": round(first.buy, 4), "export": round(first.sell, 4)}
        nxt = next((b for b in outcome.blocks if b.start > first.start), None)
        if nxt is not None:
            data["next"] = {
                "action": ACTION_KEYS[nxt.action],
                "start": _iso(nxt.start),
                "end": _iso(nxt.end),
                "kwh": round(nxt.kwh, 2),
                "price": round(nxt.price, 4),
                "indicative": nxt.indicative,
            }
    return data


def _airco_quality(diag: dict[str, Any]) -> str:
    since, interval = diag["seconds_since_step"], diag["mean_step_interval_s"]
    if diag.get("power_source") in ("power", "current"):
        return "measured"  # a W or A meter gives the power now
    if not diag["has_climate"]:
        return "no_climate"
    if diag["active"] and not diag["last_step_kwh"]:
        return "starting"  # running, no counter step since the start: power of the previous run
    if since is not None and interval and since > 2 * interval:
        return "fading"  # the counter is late: the estimate drops
    return "ok"


def _excluded(control: Any) -> dict[str, Any] | None:
    """The air conditioners that may not run on the battery (B41, SPEC-ui-airco §2.1,
    OPDRACHT-meerdere-aircos §5): the total, the fields of airco 1 as before, and ``items``."""
    from .core.aircos import shared_with

    loads = control.excluded
    if loads is None:
        return None
    now = time.monotonic()
    items = []
    shared = shared_with(control.aircos)
    power_shared = control.power_shared_with()
    for airco in control.aircos:
        load = loads.loads[airco.id]
        diag = load.diagnostics(now)
        items.append(
            {
                "id": airco.id,
                "name": airco.name or None,
                # OPDRACHT-ui-verbruiker-naam-per-soort: the panel names it by kind (airco, heat pump, charge point, consumer).
                "kind": airco.kind,
                "floor": airco.floor,
                "power_w": round(load.power(now)),
                "active": bool(diag["active"]),
                "mode": diag["mode"],
                "action": diag["action"],
                "has_climate": diag["has_climate"],
                "power_source": diag["power_source"],
                "quality": _airco_quality(diag),
                # Shared meter: power_w is that of the whole meter; do not add these up.
                "shared_with": shared.get(airco.id, []),
                # OPDRACHT-airco-buitenunit-stroom: own counter, but the meter reports the outdoor unit.
                "power_shared_with": power_shared.get(airco.id, {}).get("with", []),
            }
        )
    first = loads.first.diagnostics(now)
    return {
        "active": loads.active(),
        "power_w": round(loads.power(now)),
        "excluded_w": round(control.engine.excluded_now),
        "mode": first["mode"],
        "action": first["action"],
        "blocked_modes": first["blocked_modes"],
        "has_climate": first["has_climate"],
        "seconds_since_step": first["seconds_since_step"],
        "mean_step_interval_s": first["mean_step_interval_s"],
        "last_step_kwh": first["last_step_kwh"],
        "quality": items[0]["quality"],
        "items": items,
    }


def _airco_suggestions(hass: HomeAssistant, entities: list[str]) -> dict[str, list[str]]:
    """Sensors for *Vermogen of stroom* on the same device as the counter or climate entity (power
    first, then current), and voltage sensors (OPDRACHT-meerdere-aircos §1b)."""
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    devices = {e.device_id for e in (registry.async_get(x) for x in entities if x) if e is not None and e.device_id}
    power: list[str] = []
    current: list[str] = []
    voltage: list[str] = []
    for state in hass.states.async_all("sensor"):
        kind = state.attributes.get("device_class")
        if kind == "voltage":
            voltage.append(state.entity_id)
            continue
        entry = registry.async_get(state.entity_id)
        if entry is None or entry.device_id not in devices:
            continue
        if kind == "power":
            power.append(state.entity_id)
        elif kind == "current":
            current.append(state.entity_id)
    return {"meter": sorted(power) + sorted(current), "voltage": sorted(voltage)}


def _aircos_view(hass: HomeAssistant, entry: ZephyrConfigEntry) -> list[dict[str, Any]]:
    """The list for Instellingen → Correcties (OPDRACHT-meerdere-aircos §5)."""
    from .const import CONF_EXCLUDED_AIRCOS, CONF_EXCLUDED_CLIMATE, CONF_EXCLUDED_ENERGY
    from .core.aircos import aircos_from_options, meter_warnings, shared_with

    control = entry.runtime_data.control
    # All large consumers, also those that may run from the battery (OPDRACHT-verbruikers-temperatuur).
    aircos = (
        control.consumers
        if control is not None
        else aircos_from_options(
            entry.options, energy_key=CONF_EXCLUDED_ENERGY, climate_key=CONF_EXCLUDED_CLIMATE, list_key=CONF_EXCLUDED_AIRCOS
        )
    )
    shared = shared_with(aircos)
    warnings = meter_warnings(aircos)
    kinds = control.airco_meter_kinds() if control is not None else {}
    house = entry.runtime_data.house
    temperature = entry.runtime_data.temperature_use
    now = time.monotonic()
    out = []
    for airco in aircos:
        load = control.excluded.loads.get(airco.id) if control is not None and control.excluded is not None else None
        diag = load.diagnostics(now) if load is not None else {}
        out.append(
            airco.as_dict()
            | {
                "floor": airco.floor or (house.floor_of(airco.id, "airco") if house is not None else None),
                "learned": temperature.learned_view(airco.id) if temperature is not None and airco.temperature else None,
                # OPDRACHT-airco-koelgrens: the climate entity offers cooling (then the panel shows the cooling limit).
                "can_cool": _can_cool(hass, airco.climate_entity),
                "meter_kind": kinds.get(airco.id),
                "power_factor": diag.get("power_factor"),
                "meter_measures_more": bool(diag.get("meter_measures_more")),
                # OPDRACHT-airco-gedeelde-meter §3, §5: the others on the same counter, and a warning
                # when shared meters do not add up (power_differs / power_shared).
                "shared_with": shared.get(airco.id, []),
                # OPDRACHT-airco-buitenunit-stroom: the meter reports the outdoor unit of these too.
                "power_shared_with": (control.power_shared_with() if control is not None else {}).get(airco.id, {}).get("with", []),
                "meter_warning": warnings.get(airco.id),
                "suggestions": _airco_suggestions(hass, [airco.energy_entity, airco.climate_entity or ""]),
            }
        )
    return out


def _weather_view(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, str | None]:
    from .const import CONF_WEATHER_ENTITY

    chosen = entry.options.get(CONF_WEATHER_ENTITY) or None
    states = hass.states.async_all("weather")
    return {"chosen": chosen, "used": chosen or (states[0].entity_id if states else None)}


def _control_entities(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, str | None]:
    """Entity ids of the mode select and the live switch: the panel controls ZEPHYR through them (SPEC-ui §3)."""
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    return {
        "mode": registry.async_get_entity_id("select", DOMAIN, f"{entry.entry_id}_mode"),
        "live": registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_control"),
    }


def _solar_now(control: ZephyrControl, sets_solar: float) -> dict[str, Any]:
    """Solar now: PV on the sets plus inverters the sets do not see (power sensors or the counter's estimate)."""
    external, estimated = control.external_solar()
    return {
        "solar_w": _round(sets_solar + (external or 0.0), 0),
        "solar_sets_w": _round(sets_solar, 0),
        "solar_external_w": _round(external, 0),
        # The part of the external solar on the shed (house picture); 0 when all lies on the roof.
        "solar_external_shed_w": _round(control.external_solar_shed(), 0) if external is not None and not estimated else 0,
        "solar_estimated": bool(estimated and external is not None),
    }


def now_snapshot(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any]:
    """Everything the cards *Nu*, *Accu* and *Volgende stap* need."""
    runtime = entry.runtime_data
    control = runtime.control
    assert control is not None
    totals = runtime.totals()
    result = control.result
    settings = control.engine.settings
    modes = mode_options(runtime.planner is not None)
    outcome = runtime.planner.outcome if runtime.planner is not None else None
    return {
        "updated_at": dt_util.utcnow().isoformat(),
        "mode": str(control.engine.mode),
        "modes": [str(m) for m in modes],
        "previous_mode": str(control.previous_mode),
        "entities": _control_entities(hass, entry),
        "live": not control.shadow,
        "blockers": control.live_blockers(),
        "idle_small_24h": control.idle_small.view(time.monotonic()),
        "action": None if result is None else str(result.action),
        "reason": None if result is None else {"nl": result.reason.text("nl"), "en": result.reason.text("en")},
        "reason_code": None if result is None else str(result.reason.code),
        "setpoint_w": None if result is None else result.setpoint,
        "grid_w": None if result is None else _round(result.grid_power, 0),
        # Shadow mode: grid_w is the twin's (what the meter would show); this is the real meter.
        "grid_measured_w": None if result is None or not control.engine.twin_enabled else _round(result.measured_grid_power, 0),
        "battery_w": _round(totals.power, 0),
        **_solar_now(control, totals.solar_power),
        "soc": _round(totals.soc),
        "energy_kwh": _round(totals.energy_kwh, 2),
        "capacity_kwh": _round(totals.capacity_kwh, 2),
        "min_soc": settings.min_soc,
        "max_soc": settings.max_soc,
        "buffer_pct": float(entry.options.get(CONF_PLAN_BUFFER, 0) or 0),
        "sets_online": totals.sets_online,
        "sets_total": totals.sets_configured,
        "price_entity": bool(control.price_entity),
        "excluded": _excluded(control),
        "plan": None if outcome is None else _plan(hass, outcome),
        "curtail": runtime.curtail.view() if runtime.curtail is not None else None,
        # OPDRACHT-groepszekering-per-fase §3: the circuits that limit the sets together (why *Samen* asks less).
        "fuse_groups": control.engine.fuse_view(),
        "appliances_revision": runtime.appliances.revision if runtime.appliances is not None else None,
    }


@websocket_command({vol.Required("type"): "zephyr/subscribe"})
@callback
def ws_subscribe(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Snapshot of now, then updates (at most every 2 s) until unsubscribed or the installation unloads."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    msg_id: int = msg["id"]
    runtime = entry.runtime_data
    unsubs: list[Callable[[], None]] = []
    state: dict[str, Any] = {"last": 0.0, "timer": None, "open": True}

    @callback
    def send() -> None:
        state["timer"] = None
        if not state["open"]:
            return
        state["last"] = time.monotonic()
        connection.send_message(event_message(msg_id, {"type": "now", "data": now_snapshot(hass, entry)}))

    @callback
    def changed() -> None:
        if not state["open"] or state["timer"] is not None:
            return
        wait = THROTTLE_S - (time.monotonic() - state["last"])
        if wait <= 0:
            send()
            return

        @callback
        def later(_now: datetime) -> None:
            send()

        state["timer"] = async_call_later(hass, wait, later)

    @callback
    def close() -> None:
        state["open"] = False
        timer: CALLBACK_TYPE | None = state["timer"]
        if timer is not None:
            timer()
        for unsub in unsubs:
            unsub()
        unsubs.clear()

    @callback
    def unloaded() -> None:
        # Reload or removal: tell the panel, which subscribes again.
        if state["open"] and msg_id in connection.subscriptions:
            connection.send_message(event_message(msg_id, {"type": "unloaded"}))
        close()

    assert runtime.control is not None
    unsubs.append(runtime.control.async_add_listener(changed))
    if runtime.planner is not None:
        unsubs.append(runtime.planner.async_add_listener(changed))
    if runtime.appliances is not None:
        unsubs.append(runtime.appliances.async_add_listener(changed))
    for coordinator in runtime.coordinators.values():
        unsubs.append(coordinator.async_add_listener(changed))
    entry.async_on_unload(unloaded)

    connection.subscriptions[msg_id] = close
    connection.send_result(msg_id)
    send()


@websocket_command({vol.Required("type"): "zephyr/plan"})
@callback
def ws_plan(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Prices and plan per quarter, today 00:00 to the end of tomorrow (SPEC-ui §3.2)."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    planner = entry.runtime_data.planner
    if planner is None:
        connection.send_error(msg["id"], "no_price_source", "No price sensor chosen in the options")
        return
    connection.send_result(msg["id"], planner.view())


def _activity(entry: ZephyrConfigEntry) -> list[dict[str, Any]]:
    """What the battery did in the last 24 hours, from the cost log, as segments (start, end, action)."""
    costs = entry.runtime_data.costs
    if costs is None:
        return []
    since = dt_util.utcnow() - timedelta(hours=24)
    segments: list[dict[str, Any]] = []
    for start, record in sorted(costs.records_since(since).items()):
        action = past_action(record)
        end = start + timedelta(minutes=15)
        last = segments[-1] if segments else None
        if last is not None and last["action"] == action and last["end"] == end - timedelta(minutes=15):
            last["end"] = end
        else:
            segments.append({"action": action, "start": start, "end": end})
    return [{**s, "start": _iso(s["start"]), "end": _iso(s["end"])} for s in segments]


DIST_FIELDS = ("starts_1h", "failed_starts", "blocked_s", "learned_start_s")
"""The distributor's figures per set that the panel gets (M7c §11)."""


def _set_cycles_value(coordinator: Any, runtime: Any, entry: ZephyrConfigEntry) -> float | None:
    """Cycles of a set as the sensor shows them (OPDRACHT-sensoren-pack-cycli §2)."""
    from .sensor import _cycles_of

    if getattr(runtime, "energy", None) is None:
        return None
    cycles = _cycles_of(coordinator, runtime, runtime.energy, entry)
    return None if cycles is None or cycles.value is None else round(cycles.value, 1)


def sets_view(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any]:
    """Sets with their packs, cell balance and history (SPEC-ui §3.3).

    With serial number and IP of each set, so the user can tell them apart (1-12): this is
    the local panel. They stay out of the diagnostics, logs and repo (B18)."""
    runtime = entry.runtime_data
    control = runtime.control
    assert control is not None
    now_m = time.monotonic()
    counters = control.engine.counters(now_m)
    dist = control.engine.distributor.diagnostics(now_m) if len(runtime.coordinators) > 1 else None
    targets = control.result.targets if control.result is not None else {}
    history = runtime.packs.history if runtime.packs is not None else PackHistory()
    today = dt_util.now().date()
    sets: list[dict[str, Any]] = []
    for key, coordinator in sorted(runtime.coordinators.items(), key=lambda kv: kv[1].number):
        data = coordinator.data
        report = data.report if data is not None else None
        capacity = data.capacity.capacity_kwh if data is not None and data.capacity is not None else None
        packs: list[dict[str, Any]] = []
        names: dict[str, int] = {}
        for index, pack in enumerate(report.packs if report is not None else ()):
            info = pack_info(report.product, pack.pack_type, pack.serial) if report is not None else None
            model = info.name if info is not None else None
            names[model or "?"] = names.get(model or "?", 0) + 1
            delta = cell_delta_mv(pack.cell_voltage_min, pack.cell_voltage_max)
            is_judged = judged(pack.soc, pack.cell_voltage_max, pack.power, info.capacity_kwh if info else None)
            packs.append(
                {
                    "index": index,
                    "model": model,
                    "built_in": bool(model and model.startswith("Built-in")),
                    "number": names[model or "?"],
                    "capacity_kwh": None if info is None else info.capacity_kwh,
                    "soc": pack.soc,
                    "energy_kwh": None if info is None else round(info.capacity_kwh * pack.soc / 100, 2),
                    "power_w": round(pack.power),
                    # packData.state: 0 = rest, 1 = charging, 2 = delivering (6-12: one pack rested while the set delivered).
                    "state": None if pack.state is None else int(pack.state),
                    "temp": pack.max_temperature,
                    "cell_min_v": pack.cell_voltage_min,
                    "cell_max_v": pack.cell_voltage_max,
                    "cell_delta_mv": delta,
                    "cell_judged": is_judged,
                    "cell_status": cell_status(delta, is_judged),
                    "history": history.last_days(pack.serial, today),
                }
            )
        own_counts = counters.get(key, {})
        sets.append(
            {
                "id": key,
                "number": coordinator.number,
                "name": coordinator.name_own,
                "phase": coordinator.phase,
                # OPDRACHT-verdeler-opties §1: Set gebruiken, own maximum, own minimum SOC, capacity override.
                **coordinator.own.view(),
                "capacity_override_kwh": coordinator.capacity_override,
                # §5: a suggestion from the set's jumps; the user confirms it (never filled in).
                "phase_suggestion": control.phase_suggest.suggestion(key) if control is not None else None,
                "cycles_before": entry.subentries[coordinator.subentry_id].data.get(CONF_SET_CYCLES_BEFORE)
                if coordinator.subentry_id in entry.subentries
                else None,
                # The running count of the sensor, for the dashboard card (sets card).
                "cycles": _set_cycles_value(coordinator, runtime, entry),
                "host": coordinator.host,
                "serial": coordinator.serial,
                "model": coordinator.model_name,
                "online": bool(data is not None and data.online),
                "status": None if data is None else str(data.status),
                "soc": None if report is None else report.soc,
                "capacity_kwh": capacity,
                "energy_kwh": None if report is None or capacity is None else round(capacity * report.soc / 100, 2),
                "power_w": None if report is None else round(report.battery_power_ac),
                "solar_w": None if report is None else round(report.solar_power),
                "enclosure_temp": None if report is None else report.enclosure_temperature,
                "limits": None if report is None else {"min": report.min_soc, "max": report.max_soc},
                # OPDRACHT-setgrenzen-melding §2-3: maximum power as reported next to the model's.
                "power_limits": coordinator.power_limits(),
                "limit_changed_at": coordinator.limit_changed_at,
                "limit_previous": coordinator.limit_previous,
                "last_full": None if report is None else history.sets_full.get(report.serial),
                # OPDRACHT-ui-relais-kolommen: what the set did (acStatus, else packState), and what ZEPHYR asked.
                "relays_24h": own_counts.get("set_switches_24h"),
                "relays_commanded_24h": own_counts.get("relay_commanded_24h"),
                "packs": packs,
                # OPDRACHT-offgrid-paneel-data: the off-grid socket (None without one).
                "offgrid": entry.runtime_data.control.offgrid_view(key) if entry.runtime_data.control is not None else None,
                # M7c §11: with more than one set, what the distributor does with this set.
                "distributor": None
                if dist is None
                else {
                    "setpoint": targets.get(key),
                    "active": key in dist["active"],
                    **{k: v for k, v in dist["sets"].get(key, {}).items() if k in DIST_FIELDS},
                },
                # OPDRACHT-tekort-paneel-data: the set does less than its limit (heat); as in the diagnosis.
                "shortfall": entry.runtime_data.control.shortfall_view(key) if entry.runtime_data.control is not None else None,
                # OPDRACHT-verdeler-voorkeursset: the set that works first.
                "preferred": len(runtime.coordinators) > 1 and control.engine.settings.preferred_set == coordinator.number,
                # The set calibrates by itself (socStatus 1): since when, and until when delivering waits at most.
                "calibration": entry.runtime_data.control.set_calibration_watch.view(key)
                if entry.runtime_data.control is not None
                else None,
                # OPDRACHT-kalibratie-duur-vastleggen §5: how often and how long it calibrated before.
                "calibration_stats": entry.runtime_data.control.set_calibration_watch.stats(key)
                if entry.runtime_data.control is not None
                else None,
            }
        )
    rank = dist.get("rank") if dist is not None else None
    return {
        "now": dt_util.utcnow().isoformat(),
        "sets": sets,
        "activity_24h": _activity(entry),
        # OPDRACHT-verdeler-voorkeursset: the order per direction (set numbers), with more than one set.
        "distributor_rank": rank if rank and (rank["deliver"] or rank["charge"]) else None,
    }


def _set_numbers(runtime: Any, options: Mapping[str, Any]) -> list[str]:
    """The sets' numbers as text for *Preferred set*, the stored one included."""
    numbers = {str(c.number) for c in runtime.coordinators.values()}
    stored = str(options.get(CONF_PREFERRED_SET) or "")
    if stored.isdigit():
        numbers.add(stored)
    return sorted(numbers, key=int)


@websocket_command({vol.Required("type"): "zephyr/sets"})
@callback
def ws_sets(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Sets and their batteries for the screen Accu/Sets (SPEC-ui §4.3)."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], sets_view(hass, entry))


@websocket_command(
    {
        vol.Required("type"): "zephyr/sets/offgrid",
        vol.Required("set_id"): str,  # not "id": that is the message number of the websocket
        vol.Required("mode"): vol.In(["on", "off"]),
    }
)
@require_admin
@async_response
async def ws_sets_offgrid(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The off-grid socket of a set on or off (OPDRACHT-offgrid-paneel-data §2): writes only
    ``gridOffMode``, then checks it; the panel refreshes zephyr/sets."""
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    why = await control.async_set_offgrid(msg["set_id"], msg["mode"])
    if why is not None:
        connection.send_error(
            msg["id"], why, "ZEPHYR writes nothing in shadow mode" if why == "shadow" else "This set has no off-grid socket"
        )
        return
    connection.send_result(msg["id"], {})


@websocket_command(
    {
        vol.Required("type"): "zephyr/sets/update",
        vol.Required("sets"): [
            {
                vol.Required("id"): str,
                vol.Optional("name"): vol.Any(None, vol.All(str, vol.Length(max=SET_NAME_MAX))),
                vol.Optional("phase"): vol.Any(None, "", vol.In(PHASES)),
                vol.Optional("cycles_before"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100_000))),
                # OPDRACHT-verdeler-opties §1: per set, live (no reload).
                vol.Optional("use"): bool,
                vol.Optional("max_charge"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=10_000))),
                vol.Optional("max_deliver"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=0, max=10_000))),
                vol.Optional("min_soc"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=5, max=90))),
                # OPDRACHT-groepszekering-per-fase §2: the circuit of the set (empty: by its phase).
                vol.Optional("group"): vol.Any(None, "", vol.In(["A", "B", "C", "D"])),
                vol.Optional("capacity_kwh"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0.1, max=100))),
            }
        ],
    }
)
@require_admin
@callback
def ws_sets_update(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Own name and phase per set (OPDRACHT-sets-naam-fase §1–2). Shown only: no reload."""
    from .config_flow import set_title
    from .coordinator import SetOwn

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    by_id = entry.runtime_data.coordinators
    general_min = entry.runtime_data.control.engine.settings.min_soc if entry.runtime_data.control is not None else 0.0
    for item in msg["sets"]:
        if item["id"] not in by_id:
            connection.send_error(msg["id"], "not_found", f"Unknown set {item['id']}")
            return
        if item.get("min_soc") is not None and item["min_soc"] <= general_min:
            # B24: only higher than the general minimum (which is what the device itself keeps).
            connection.send_error(msg["id"], "invalid_format", f"min_soc must be above the general {general_min:g} %")
            return
    asked = {item["id"]: item["use"] for item in msg["sets"] if "use" in item}
    if not any(asked.get(key, c.own.use) for key, c in by_id.items()):
        connection.send_error(msg["id"], "invalid_format", "At least one set stays in use")
        return
    changed = 0
    for item in msg["sets"]:
        coordinator = by_id[item["id"]]
        subentry = entry.subentries[coordinator.subentry_id]
        data = dict(subentry.data)
        for key, conf in (("name", CONF_SET_NAME), ("phase", CONF_SET_PHASE), ("group", CONF_SET_GROUP)):
            if key not in item:
                continue
            value = item[key].strip() if isinstance(item[key], str) else item[key]
            if value:
                data[conf] = value
            else:
                data.pop(conf, None)
        for key, conf in (("max_charge", CONF_SET_MAX_CHARGE), ("max_deliver", CONF_SET_MAX_DELIVER), ("min_soc", CONF_SET_MIN_SOC)):
            if key in item:
                if item[key]:
                    data[conf] = item[key]
                else:
                    data.pop(conf, None)
        if "use" in item:
            if item["use"]:
                data.pop(CONF_SET_USE, None)  # on is the default
            else:
                data[CONF_SET_USE] = False
        if "capacity_kwh" in item:
            if item["capacity_kwh"]:
                data[CONF_CAPACITY_OVERRIDE] = round(float(item["capacity_kwh"]), 2)
            else:
                data.pop(CONF_CAPACITY_OVERRIDE, None)
        if "cycles_before" in item:  # OPDRACHT-sensoren-pack-cycli §2: added to the own count
            if item["cycles_before"]:
                data[CONF_SET_CYCLES_BEFORE] = round(float(item["cycles_before"]), 1)
            else:
                data.pop(CONF_SET_CYCLES_BEFORE, None)
        name = data.get(CONF_SET_NAME) or None
        title = set_title(coordinator.number, coordinator.model_name, name)
        if data == dict(subentry.data) and title == subentry.title:
            continue
        entry.runtime_data.quiet_updates += 1
        if not hass.config_entries.async_update_subentry(entry, subentry, data=data, title=title):
            entry.runtime_data.quiet_updates -= 1
        coordinator.name_own = name
        coordinator.phase = data.get(CONF_SET_PHASE) or None
        coordinator.own = SetOwn.from_data(data)
        override = data.get(CONF_CAPACITY_OVERRIDE)
        coordinator.capacity_override = float(override) if override else None
        changed += 1
    connection.send_result(msg["id"], {"changed": changed, "reload": False})


@websocket_command({vol.Required("type"): "zephyr/peak"})
@callback
def ws_peak(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """OPDRACHT-capaciteitstarief §6/§10: the card *Kwartierpiek*: the running quarter, the month,
    what shaving saved, the last quarter that went over, the tariff and the reserve."""
    from .core.peak import panel_view

    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if entry is None or control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    totals = entry.runtime_data.totals()
    settings = control.engine.settings
    usable = (totals.capacity_kwh or 0.0) * max(settings.max_soc - settings.min_soc, 0.0) / 100
    reserve, source = control.peak_reserve_kwh(usable, max(totals.sets_online, 1))
    view = panel_view(control.engine.peak_view(time.time()), control.peak_tariff())
    connection.send_result(
        msg["id"],
        {**view, "possible": control.peak_possible, "reserve": {"kwh": round(reserve, 2), "source": source}},
    )


@websocket_command({vol.Required("type"): "zephyr/battery_days"})
@async_response
async def ws_battery_days(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """What the battery did per day, the last 7 days, from the cost log (SPEC-ui §4.3)."""
    from .core.battery_days import battery_days

    entry = _entry(hass)
    costs = entry.runtime_data.costs if entry is not None else None
    control = entry.runtime_data.control if entry is not None else None
    if entry is None or costs is None or control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    runtime = entry.runtime_data
    settings = control.engine.settings
    today = dt_util.now().date()
    records = await costs.async_records(today - timedelta(days=6), today)
    capacity = runtime.totals().capacity_kwh
    usable = None if not capacity else capacity * max(settings.max_soc - settings.min_soc, 0) / 100
    tz = dt_util.get_default_time_zone()
    connection.send_result(msg["id"], battery_days(records, today, tz, usable, capacity or None))


def _source_status(hass: HomeAssistant, entry: ZephyrConfigEntry, key: str, value: Any) -> dict[str, Any] | None:
    """How a source is doing, for the line under it (e.g. "every 1 s", "96 quarter prices")."""
    from .const import CONF_EXCLUDED_CLIMATE, CONF_EXCLUDED_ENERGY, CONF_P1_ENTITY, CONF_P1_EXPORT, CONF_P1_IMPORT, CONF_PRICE_ENTITY

    if not value:
        return {"state": "unset"}
    ids = value if isinstance(value, list) else [value]
    missing = [e for e in ids if hass.states.get(e) is None]
    if missing:
        return {"state": "missing", "entities": missing}
    runtime = entry.runtime_data
    if key == CONF_EXCLUDED_CLIMATE:
        climate = hass.states.get(value)
        assert climate is not None
        if climate.state in ("unavailable", "unknown"):
            return {"state": "unavailable"}
        return {"state": "ok", "mode": climate.state, "action": climate.attributes.get("hvac_action")}
    if key == CONF_EXCLUDED_ENERGY and runtime.control is not None and runtime.control.excluded is not None:
        diag = runtime.control.excluded.first.diagnostics(time.monotonic())
        if not diag["mean_step_interval_s"]:
            return {"state": "ok", "no_step": True}
        return {"state": "ok", "step_kwh": diag["last_step_kwh"], "step_interval_s": diag["mean_step_interval_s"]}
    if key in (CONF_P1_ENTITY, CONF_P1_IMPORT, CONF_P1_EXPORT) and runtime.control is not None:
        result = runtime.control.result
        interval = None if result is None else result.p1_interval
        slow_after = runtime.control.engine.settings.slow_p1_interval
        return {
            "state": "ok",
            "interval_s": None if interval is None else round(interval, 1),
            # OPDRACHT-nul-op-de-meter-eenvoudig §D: the panel shows the grid targets for a slow meter.
            "slow": None if interval is None else interval > slow_after,
            "slow_after_s": slow_after,
        }
    if key == CONF_PRICE_ENTITY:
        # OPDRACHT-prijsbron-all-in-dubbel: no prices is an error (the planner cannot plan); a
        # supplier's sensor is a valid source, prices ahead from Tibber's own or EnergyZero.
        from .price_sources import table_supplier
        from .prices import supplier_ahead

        slots = runtime.planner.inputs.get("price_slots") if runtime.planner is not None else None
        out: dict[str, Any] = {"state": "ok", "price_slots": slots}
        ahead = supplier_ahead(value)
        if ahead is not None:
            now = dt_util.utcnow()
            out.update({"source": "supplier", "ahead": ahead.ahead_source(now) or "energyzero", "price_slots": ahead.ahead(now)})
            own = table_supplier(hass, value)
            chosen = runtime.tariffs.supplier if runtime.tariffs is not None else None
            if own and chosen and chosen != own:
                out["supplier_mismatch"] = {"sensor": own, "tariffs": chosen}  # a line only, no notice
            slots = out["price_slots"]
        if slots == 0:
            out.update({"state": "error", "reason": "no_prices"})
        return out
    return {"state": "ok"}


def settings_view(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any]:
    """Groups, fields, values and source status for the screen Instellingen (SPEC-ui §3.4)."""
    from .const import (
        CONF_PEAK_RESERVE,
        CONF_PEAK_TARGET,
        CONF_TARIFF_COUNTRY,
        CONF_TARIFF_FIXED_MONTH,
        CONF_TARIFF_FIXED_SUPPLY,
        CONF_TARIFF_FIXED_SUPPLY_OFFPEAK,
        CONF_TARIFF_GRID_AREA,
        CONF_TARIFF_REGION,
        CONF_TARIFF_SUPPLIER,
        TARIFF_FIXED,
        TARIFF_OWN,
    )
    from .settings_schema import FIELDS, GROUPS, is_modified

    options = dict(entry.options)
    runtime = entry.runtime_data
    provider = runtime.tariffs
    supplier = options.get(CONF_TARIFF_SUPPLIER, TARIFF_OWN)
    fixed_label = (
        "Vast of variabel contract (eigen bedragen)"
        if hass.config.language.startswith("nl")
        else "Fixed or variable contract (own amounts)"
    )
    suppliers: list[dict[str, Any]] = [{"value": TARIFF_OWN, "label": None}, {"value": TARIFF_FIXED, "label": fixed_label}]
    in_use: dict[str, Any] = {}
    table_values: dict[str, Any] = {}
    table = provider.table if provider is not None else None
    if provider is not None:
        if table is not None:
            suppliers += table.supplier_choices()
        in_use = provider.tariffs_for(dt_util.now().date()).as_dict()
        table_values = provider.field_info(dt_util.now().date())
    # OPDRACHT-tarieven-land-netgebied: the country (stored, else of the supplier, else HA's), the
    # Belgian grid areas and the capacity tariff of the chosen one.
    country = tariff_country(hass, options, table)
    grid_areas = table.grid_areas() if table is not None else {}
    area = options.get(CONF_TARIFF_GRID_AREA)
    capacity = table.capacity_tariff(area, dt_util.now().date()) if table is not None and area and country == "BE" else None
    groups: list[dict[str, Any]] = []
    for group in GROUPS:
        fields = []
        for field in (f for f in FIELDS if f.group == group):
            value = options.get(field.key, field.default)
            if field.key == "group_fuse" and value is None and len(runtime.coordinators) < 2:
                continue  # only with more than one set (1-12); shown again once filled in
            item = field.as_dict() | {"value": value, "modified": is_modified(field, options)}
            if field.key == CONF_TARIFF_SUPPLIER:
                item["choices"] = suppliers
            if field.key == CONF_TARIFF_COUNTRY:
                # OPDRACHT-instellingen-eigen-waarde §2: the stored choice, and what ZEPHYR takes without one.
                item["value"] = options.get(CONF_TARIFF_COUNTRY) or None
                item["auto_value"] = tariff_country(hass, {k: v for k, v in options.items() if k != CONF_TARIFF_COUNTRY}, table)
            if field.key == CONF_TARIFF_REGION and table is not None and area:
                # The region of the chosen grid area (what ZEPHYR uses when no region is stored).
                item["auto_value"] = table.grid_area_region(area)
            if field.key == CONF_TARIFF_GRID_AREA:
                item["grid_areas"] = grid_areas
            if field.key == CONF_SOLAR_ENERGY:
                # OPDRACHT-zonteller-dagreset §2: the chosen counters that look like a counter of
                # today (the panel hints that a lifetime counter is more reliable; still allowed).
                item["daily"] = [e for e in solar_counter_entities(options) if looks_daily(hass, e)]
            if field.key == CONF_PREFERRED_SET:
                # The sets by number; the panel writes their names. A stored set that is gone stays choosable.
                item["value"] = options.get(CONF_PREFERRED_SET) or ""
                item["choices"] = [{"value": value, "label": None} for value in ["", *_set_numbers(runtime, options)]]
            if field.tariff:
                # P4 §6: every margin can be set; empty = the table's value (shown with source and date).
                item["active"] = True
                item["in_use"] = in_use.get(field.key.removeprefix("tariff_"))
                item["table"] = table_values.get(field.key.removeprefix("tariff_"))
            if field.key in ("max_charge_power", "max_deliver_power") and runtime.control is not None:
                # OPDRACHT-ui-setgrenzen: the automatic total (sum of what the online sets report).
                parts = runtime.control.auto_power_parts()["charge" if field.key == "max_charge_power" else "deliver"]
                item["auto_value"] = sum(parts)
                item["auto_parts"] = parts
            if field.key in ("min_power_deliver", "min_power_charge") and runtime.control is not None:
                # MEET-W9 §7.1.6: the model's standard (empty) and the floor below which it is refused.
                deliver, charge, source, floor = runtime.control.min_power_model()
                charging = field.key == "min_power_charge"
                item["auto_value"] = charge if charging else deliver
                item["auto_source"] = source
                item["model_floor"] = floor[1] if charging else floor[0]
                item["models"] = sorted({c.model_name for c in runtime.coordinators.values() if c.model_name})
            if field.key == "group_fuse":
                # M7c §6: empty with more than one set = 16 A.
                from .core.engine import DEFAULT_GROUP_FUSE

                item["auto_value"] = DEFAULT_GROUP_FUSE if len(runtime.coordinators) > 1 else None
            if field.key == CONF_PEAK_TARGET and runtime.control is not None:
                # Empty = automatic: the month peak so far, at least 2.5 kW.
                item["auto_value"] = round(runtime.control.engine.peak.auto_target_kw(), 2)
            if field.key == CONF_PEAK_RESERVE and runtime.control is not None:
                # Empty = 2 kWh per set, at most 30 % of the usable charge.
                totals = runtime.totals()
                settings = runtime.control.engine.settings
                usable = (totals.capacity_kwh or 0.0) * max(settings.max_soc - settings.min_soc, 0.0) / 100
                item["auto_value"] = round(runtime.control.peak_reserve_auto(usable, max(totals.sets_online, 1)), 2)
            if field.key == CONF_TARIFF_FIXED_MONTH and provider is not None:
                # Belgium: empty = the supplier's fee + data management incl. VAT; Netherlands: none.
                item["auto_value"] = provider.auto_fixed_month(dt_util.now().date())
            if field.key == CONF_TARIFF_FIXED_SUPPLY_OFFPEAK and options.get(CONF_TARIFF_FIXED_SUPPLY) is not None:
                # Empty = one rate: the supply rate also off-peak.
                item["auto_value"] = options.get(CONF_TARIFF_FIXED_SUPPLY)
            if field.key == "main_fuse":
                # Empty = by the connection (1 × 35 A, 3 × 25 A): the panel shows it as the automatic value.
                from .control import main_fuse

                item["auto_value"] = main_fuse({k: v for k, v in options.items() if k != "main_fuse"})
            if field.group in ("sources", "corrections") and field.kind in ("entity", "entities"):
                item["status"] = _source_status(hass, entry, field.key, value)
            fields.append(item)
        groups.append({"key": group, "fields": fields, "modified": sum(1 for f in fields if f["modified"])})
    return {
        "groups": groups,
        "supplier": supplier,
        # OPDRACHT-prijsbron-all-in-dubbel §4: no supplier (or own tariffs) with a supplier's price
        # sensor: the tariffs of that supplier count (Tibber → ``tibber``).
        "supplier_from_sensor": provider.supplier if provider is not None and getattr(provider, "from_sensor", False) else None,
        # OPDRACHT-eigen-tarieven-apart: with a supplier from the table only the table's margins
        # count; own amounts are kept and count again with own tariffs.
        "tariffs_own_kept": True,
        # OPDRACHT-p1-stil-in-balans §2.3: the P1 sensor reports a change only (notice in Instellingen).
        "p1_reports_on_change_only": bool(
            runtime.control is not None and runtime.control.engine.p1_profile_view(time.monotonic()).get("reports_on_change_only")
        ),
        "own_not_counted": [] if provider is None else list(provider.ignored_own),
        "tariffs_source": in_use.get("source"),
        "tariff_country": country,
        "grid_areas": grid_areas,
        "capacity_tariff": capacity,
        # Core 0.11: a supplier of a country without rules yet (Belgium until P5b): no prices, a note.
        "supplier_unsupported": "country" in (in_use.get("missing") or []),
        # Core 0.12: what the tariffs miss now (``grid_area`` for Belgian prices, ``markup_export``, …).
        "tariffs_missing": list(in_use.get("missing") or []),
        "vacation": _vacation(hass, entry),
        "house": runtime.house.view() if runtime.house is not None else [],
        "house_picture": runtime.house.picture_view() if runtime.house is not None else None,
        "aircos": _aircos_view(hass, entry),
        # OPDRACHT-afknijpen-meerdere-omvormers: the inverters ZEPHYR curtails at a negative price.
        "curtail_inverters": _curtail_inverters_view(entry),
        # OPDRACHT-airco-standen: the modes an air conditioner can choose (chips per air conditioner).
        "airco_modes": list(HVAC_MODE_CHOICES),
        # OPDRACHT-verbruikers-temperatuur: the forecast for the outdoor temperature (chosen, or the first weather.*).
        "weather": _weather_view(hass, entry),
        # OPDRACHT-zonneladen-instelbaar: for the hint below the solar thresholds.
        "min_power": runtime.control.engine.settings.min_power if runtime.control is not None else None,
        # The panel hides the markup within saldering once it has ended (as in zephyr/savings).
        "saldering_until": _saldering_until(runtime.costs),
    }


def _saldering_until(costs: Any) -> str | None:
    """End of saldering while it is still ahead, else None (ended). Without the cost log the default end."""
    from dataclasses import fields

    from .core.costs import Tariffs

    today = dt_util.now().date()
    if costs is not None:
        until = costs.tariffs.tariffs_for(today).saldering_until
    else:
        until = next(f.default for f in fields(Tariffs) if f.name == "saldering_until")
    return until.isoformat() if until > today else None


def _vacation(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any] | None:
    """Vacation now (B42) and the entities the panel switches it with (one path, like automations)."""
    from homeassistant.helpers import entity_registry as er

    vacation = entry.runtime_data.vacation
    if vacation is None:
        return None
    state = vacation.state
    registry = er.async_get(hass)

    def iso(moment: Any) -> str | None:
        return None if moment is None else dt_util.as_local(moment).isoformat()

    return {
        "active": vacation.active(),
        "manual": state.manual,
        "auto": state.auto,
        "until": iso(state.until),
        "started": iso(state.started),
        "entities": {
            "switch": registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_vacation"),
            "until": registry.async_get_entity_id("datetime", DOMAIN, f"{entry.entry_id}_vacation_until"),
        },
    }


@websocket_command({vol.Required("type"): "zephyr/settings/get"})
@callback
def ws_settings_get(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Settings of the installation; everyone may read them, only administrators change them (UI-7)."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    view = settings_view(hass, entry)
    view["can_edit"] = bool(connection.user is not None and connection.user.is_admin)
    connection.send_result(msg["id"], view)


@websocket_command(
    {
        vol.Required("type"): "zephyr/settings/set",
        vol.Optional("changes", default={}): {str: vol.Any(None, bool, int, float, str, [str])},
        vol.Optional("reset", default=[]): [str],
    }
)
@require_admin
@async_response
async def ws_settings_set(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Change settings (UI-7). Sources reload ZEPHYR; the rest goes live without a reload."""
    from .const import TARIFF_FIXED, TARIFF_OWN
    from .settings_schema import apply_changes

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    provider = entry.runtime_data.tariffs
    suppliers = [TARIFF_OWN, TARIFF_FIXED]
    table = provider.table if provider is not None else None
    areas: list[str] = []
    if table is not None:
        suppliers += [c["value"] for c in table.supplier_choices()]
        areas = [a["value"] for region in table.grid_areas().values() for a in region]
    result = apply_changes(
        entry.options,
        msg["changes"],
        msg["reset"],
        suppliers=suppliers,
        entity_ok=lambda entity_id: hass.states.get(entity_id) is not None,
        choices={"tariff_grid_area": areas, CONF_PREFERRED_SET: _set_numbers(entry.runtime_data, entry.options)},
    )
    if table is not None and not result.errors:
        # OPDRACHT-tarieven-land-netgebied: the supplier must be of the country, the grid area of the region.
        new = result.options
        # Without a chosen country: the one shown before this change (not the new supplier's own).
        country = str(new["tariff_country"]) if new.get("tariff_country") else tariff_country(hass, entry.options, table)
        supplier = new.get("tariff_supplier")
        if supplier not in (None, TARIFF_OWN, TARIFF_FIXED) and table.supplier_country(supplier) not in (None, country):
            result.errors["tariff_supplier" if "tariff_supplier" in msg["changes"] else "tariff_country"] = "wrong_country"
        area = new.get("tariff_grid_area")
        if area and country == "BE" and new.get("tariff_region") and table.grid_area_region(area) != new.get("tariff_region"):
            result.errors["tariff_grid_area" if "tariff_grid_area" in msg["changes"] else "tariff_region"] = "wrong_region"
    control = entry.runtime_data.control
    if control is not None:
        # MEET-W9 §7.1.2: not below what the model reaches stably.
        _deliver, _charge, _source, floor = control.min_power_model()
        for key, low in (("min_power_deliver", floor[0]), ("min_power_charge", floor[1])):
            value = result.options.get(key)
            if key in msg["changes"] and value is not None and float(value) < low:
                result.errors[key] = "below_model_floor"
    if result.errors:
        connection.send_result(msg["id"], {"ok": False, "errors": result.errors})
        return
    if result.changed:
        hass.config_entries.async_update_entry(entry, options=result.options)
    connection.send_result(msg["id"], {"ok": True, "changed": list(result.changed), "reload": result.reload})


def events_view(entry: ZephyrConfigEntry) -> dict[str, Any]:
    """Recent events and today's write counters for the screen Diagnose (SPEC-ui §4.5)."""
    from .core.events import events_from_log

    runtime = entry.runtime_data
    control = runtime.control
    assert control is not None
    now = time.monotonic()
    counts = control.engine.counters(now)
    sets = []
    for key, coordinator in sorted(runtime.coordinators.items(), key=lambda kv: kv[1].number):
        c = counts.get(key, {})
        writer = control.writers.get(key)
        w = writer.stats.snapshot(now) if writer is not None else {}
        sets.append(
            {
                "number": coordinator.number,
                "ram_24h": c.get("ram_24h", 0),
                "flash_24h": c.get("flash_24h", 0),
                # OPDRACHT-ui-relais-kolommen: what ZEPHYR sent, and what the set did (acStatus, else packState).
                "relay_commanded_24h": c.get("relay_commanded_24h", 0),
                "set_switches_24h": c.get("set_switches_24h"),
                "set_source": c.get("set_source"),
                "failed_24h": w.get("failed_24h", 0),
                "last_error": w.get("last_error"),
                # OPDRACHT-apparaten-relais-naar-paneel §2: day totals, oldest first, with relay_by_cause.
                "days": _days(c),
            }
        )
    # In shadow mode the engine counts what it would send; nothing reaches the set.
    return {
        "entry_id": entry.entry_id,
        "shadow": control.shadow,
        "events": _with_set_events(events_from_log(control.log), runtime),
        "sets": sets,
        "profile": _profile(runtime.planner),
        "energy": runtime.energy.diagnostics() if runtime.energy is not None else None,
        "peaks": [{"day": day, **values} for day, values in sorted(control.peak_days.items())],
    }


def _with_set_events(events: list[dict[str, Any]], runtime: Any) -> list[dict[str, Any]]:
    """The log's events plus each set's ``max_limit`` (a maximum changed by another system;
    OPDRACHT-setgrens-gebeurtenis-diagnose), newest first, at most ``MAX_EVENTS``."""
    from datetime import UTC, datetime

    from .core.events import MAX_EVENTS

    now_mono, now_wall = time.monotonic(), time.time()
    extra = []
    for coordinator in runtime.coordinators.values():
        for at, kind, details in list(coordinator.events):
            if kind != "max_limit" or at is None:
                continue
            wall = datetime.fromtimestamp(now_wall - (now_mono - at), UTC).isoformat(timespec="seconds")
            extra.append(
                {
                    "time": wall,
                    "kind": "max_limit",
                    "set": coordinator.number,
                    "charge": details.get("charge"),
                    "deliver": details.get("deliver"),
                }
            )
    if not extra:
        return events

    def moment(event: dict[str, Any]) -> float:
        try:
            return datetime.fromisoformat(str(event.get("time"))).timestamp()
        except ValueError:
            return 0.0

    return sorted([*events, *extra], key=moment, reverse=True)[:MAX_EVENTS]


def _days(counts: Mapping[str, Any]) -> list[Any]:
    """The counters' day totals, oldest first, the last 7."""
    days = counts.get("days")
    return list(days)[-7:] if isinstance(days, list) else []


def _profile(planner: Any) -> dict[str, Any] | None:
    """The learned use per hour the planner works with (house, and the air conditioner apart; B41)."""
    from .core.load_profile import MIN_COUNT, WEEKEND, WORKDAY

    if planner is None:
        return None
    house, airco = planner.profile, planner.excluded_profile

    def day(kind: str) -> dict[str, Any]:
        return {
            "house": [round(v, 3) for v in house.values[kind]],
            "airco": [round(v, 3) for v in airco.values[kind]] if planner.excluded_entity else [],
            "counts": list(house.counts[kind]),
            "min_count": MIN_COUNT[kind],
        }

    return {
        "source": planner.profile_source,
        "hours": house.mean_count,
        "mean": round(house.mean, 3),
        "workday": day(WORKDAY),
        "weekend": day(WEEKEND),
    }


@websocket_command({vol.Required("type"): "zephyr/events"})
@callback
def ws_events(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The last 100 events from the decision log and the counters of the last 24 hours."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], events_view(entry))


SAVINGS_DAYS = 30


def _backfill_price(costs: Any) -> str:
    """Price for the backfill: the price sensor only if HA keeps statistics of it (state_class), otherwise EnergyZero."""
    from .core.backfill import PRICE_ENERGYZERO
    from .prices import is_all_in, supplier_ahead

    if is_all_in(costs.price_entity) or supplier_ahead(costs.price_entity) is not None:
        return PRICE_ENERGYZERO  # its statistics are all-in prices, not the market
    state = price_state(costs.hass, costs.price_entity)
    return costs.price_entity if state is not None and state.attributes.get("state_class") else PRICE_ENERGYZERO


def savings_view(entry: ZephyrConfigEntry) -> dict[str, Any]:
    """What the battery saved: today, this week, month and year, and the last 30 days (cost log, B38)."""
    from datetime import timedelta as _td

    from .core.costs import Summary, summarize

    costs = entry.runtime_data.costs
    assert costs is not None
    today = dt_util.now().date()
    tariffs = costs.tariffs.tariffs_for(today)
    week_start = today - _td(days=today.weekday())

    def period(summary: Summary) -> dict[str, Any]:
        d = summary.as_dict()
        keys = ("cost", "cost_no_battery", "savings_battery", "savings_solar_via_battery", "savings_trade", "charge_kwh", "discharge_kwh")
        gaps = d["missing_quarters"] + d["quarters_without_price"]
        return {
            **{k: d[k] for k in keys},
            "days": summary.days,
            "quarters": d["quarters"],
            "incomplete_quarters": gaps,  # only what could not be filled: the amounts are too low
            "missing_quarters": gaps,
            "estimated_quarters": d["estimated_quarters"],
            "price_interpolated_quarters": d["price_interpolated_quarters"],
            # OPDRACHT-besparing-zon: null without a solar counter or without any quarter with solar.
            **{
                k: d[k] if d["includes_solar"] else None
                for k in (
                    "cost_no_solar",
                    "savings_solar",
                    "savings_total",
                    "solar_direct_value",
                    "solar_export_value",
                    "solar_bonus_value",
                    "solar_kwh",
                    "solar_direct_kwh",
                    "export_kwh",
                    "self_consumption",
                )
            },
            "includes_solar": d["includes_solar"],
            # Priced quarters without a solar value; the solar savings are over the others.
            "solar_quarters_missing": d["solar_quarters_missing"] if d["includes_solar"] else 0,
        }

    days: list[dict[str, Any]] = []
    stored = costs.days
    since = min(stored) if stored else None
    for i in range(SAVINGS_DAYS - 1, -1, -1):
        day = today - _td(days=i)
        key = day.isoformat()
        if since is None or key < since:
            continue
        totals = stored.get(key)
        if totals is None:
            days.append({"day": key, "savings_battery": None, "incomplete": True})
            continue
        day_summary = Summary(days=1, totals=dict(totals))
        saved = day_summary.savings_battery
        solar_saved = day_summary.savings_solar
        gaps = bool(totals.get("incomplete") or totals.get("no_price"))
        # Today is still running; an earlier day with fewer than 92 quarters (the shortest day) misses some.
        short = day != today and totals.get("quarters", 0) < 92
        days.append(
            {
                "day": key,
                "savings_battery": None if saved is None else round(saved, 2),
                "savings_solar": None if solar_saved is None else round(solar_saved, 2),
                "incomplete": gaps or short,
                "estimated": bool(totals.get("estimated")),
                "hourly": totals.get("source") is not None,
            }
        )
    # OPDRACHT-besparing-gisteren: yesterday is a closed day in the log; fewer than 92 quarters (the
    # shortest day) means incomplete, as for the day bars. None before the first full day.
    yesterday = today - _td(days=1)
    y_totals = stored.get(yesterday.isoformat())
    y_period: dict[str, Any] | None = None
    if y_totals is not None:
        y_period = period(summarize(stored, yesterday, yesterday, costs.tariffs.tariffs_for(yesterday)))
        y_period["short"] = y_totals.get("quarters", 0) < 92
    return {
        "periods": {
            "today": period(costs.summary("today")),
            "yesterday": y_period,
            "week": period(summarize(stored, week_start, today, tariffs)),
            "month": period(costs.summary("month")),
            "year": period(costs.summary("year")),
        },
        "days": days,
        "since": since,
        "measured_since": costs.measured_since,
        # OPDRACHT-voorlopige-prijzen: EnergyZero did not answer, interpolated prices stay.
        "prices_final": costs.prices_final,
        "backfilled_days": sum(1 for v in stored.values() if v.get("source") is not None),
        "can_backfill": bool(costs.import_counters and costs.export_counters),
        # One counter: as before; more counters: the list (the dialog picks one, so it stays empty).
        "defaults": {
            "solar_entity": costs.solar_entities[0] if len(costs.solar_entities) == 1 else None,
            "solar_entities": costs.solar_entities,
            "price_entity": _backfill_price(costs),
        },
        "saldering_until": tariffs.saldering_until.isoformat() if tariffs.saldering_until > today else None,
        "bill": _bill(entry, costs, today),
    }


def _bill(entry: ZephyrConfigEntry, costs: Any, today: Any) -> dict[str, Any]:
    """Expected bill of the month and the year so far (OPDRACHT-energierekening)."""
    from .core.bill import bill

    now = dt_util.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    advance = entry.options.get(CONF_TARIFF_ADVANCE_MONTH)
    return bill(
        costs.days,
        today,
        (now - midnight).total_seconds() / 86400,
        costs.summary("month"),
        costs.summary("year"),
        costs.tariffs.tariffs_for(today).fixed_month,
        float(advance) if advance else None,
        _capacity(entry, today),
    )


def _capacity(entry: ZephyrConfigEntry, today: Any) -> dict[str, Any] | None:
    """The capacity tariff on the bill: only with Belgian tariffs in Flanders, whether peak
    shaving is on or not (the meter's peak counts anyway)."""
    from .core.peak import capacity_costs

    control = entry.runtime_data.control
    if control is None or not control.peak_possible:
        return None
    view = control.engine.peak_view(time.time())
    if view["month"]["month"] is None:
        return None
    return capacity_costs(view, control.peak_tariff()["eur_per_kw_month"], today.year)


@websocket_command({vol.Required("type"): "zephyr/savings"})
@callback
def ws_savings(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Screen Besparing (M6 part 2)."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.costs is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], savings_view(entry))


@websocket_command({vol.Required("type"): "zephyr/plan_check", vol.Optional("days", default=14): vol.All(int, vol.Range(min=1, max=400))})
@callback
def ws_plan_check(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Plan against reality per day: the day-ahead plan next to what was measured (B38)."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.costs is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], entry.runtime_data.costs.plan_check(msg["days"]))


def _battery_label(entry: ZephyrConfigEntry) -> str | None:
    """ "SolarFlow 2400 Pro + 3 × AB3000L" per set, for the house picture (no serial numbers)."""
    labels: list[str] = []
    for coordinator in sorted(entry.runtime_data.coordinators.values(), key=lambda c: c.number):
        data = coordinator.data
        report = data.report if data is not None else None
        counts: dict[str, int] = {}
        if report is None:
            labels.append(coordinator.model_name)
            continue
        for pack in report.packs:
            info = pack_info(report.product, pack.pack_type, pack.serial)
            if info is None or info.name.startswith("Built-in"):
                continue
            counts[info.name] = counts.get(info.name, 0) + 1
        packs = " + ".join(f"{n} × {name}" for name, n in counts.items())
        name = coordinator.model_name
        labels.append(f"{name} + {packs}" if packs else name)
    return " · ".join(labels) or None


def stroom_view(entry: ZephyrConfigEntry) -> dict[str, Any]:
    """Screen Stroom: energy per route and airco today (closed quarters), and the zero score."""
    from .core import stroom

    runtime = entry.runtime_data
    start = dt_util.as_utc(dt_util.start_of_local_day())
    records = list(runtime.costs.records_since(start).values()) if runtime.costs is not None else []
    control = runtime.control
    today = stroom.routes(records)
    from .stroom_devices import known_today_kwh

    # OPDRACHT-airco-gemeten-verbruik: measured use and excluded part per air conditioner. Quarters
    # from before 0.8.219 have no measured use (their ``aircos_kwh`` was the excluded part): they
    # add to the excluded part only, and today is marked incomplete. No estimate afterwards.
    used: dict[str, float] = {}
    aside: dict[str, float] = {}
    complete = True
    single = runtime.control.aircos[0].id if runtime.control is not None and len(runtime.control.aircos) == 1 else None
    for record in records:
        new_style = "aircos_excluded_kwh" in record
        if not new_style and record.get("excluded_kwh") is not None:
            complete = False
            if single is not None and not record.get("aircos_kwh"):
                aside[single] = aside.get(single, 0.0) + float(record["excluded_kwh"] or 0.0)
        for key, kwh in (record.get("aircos_kwh") or {}).items():
            target = used if new_style else aside
            target[key] = target.get(key, 0.0) + float(kwh or 0.0)
        for key, kwh in (record.get("aircos_excluded_kwh") or {}).items():
            aside[key] = aside.get(key, 0.0) + float(kwh or 0.0)
    devices = runtime.house.view(used if records else None, aside if records else None, complete) if runtime.house is not None else []
    known = known_today_kwh(devices)
    return {
        "today": today,
        "devices": devices,
        "rest_today_kwh": round(max(0.0, today["house_kwh"] - known), 3) if devices else None,
        "battery_label": _battery_label(entry),
        "picture": runtime.house.picture_view() if runtime.house is not None and runtime.house.picture["custom"] else None,
        "house_style": runtime.house.picture["style"] if runtime.house is not None else "default",
        "zero": control.zero.view() if control is not None else None,
        "regulation": control.regulation.view(time.monotonic()) if control is not None else None,
        "live": control is not None and not control.shadow,
        "airco_set": control is not None and control.excluded is not None,
        "shadow_today": _shadow_today(control),
    }


def _shadow_today(control: Any) -> dict[str, Any] | None:
    """OPDRACHT-tweeling-soc-profiel §2.2: *ZEPHYR tegen huidige regeling, vandaag* (shadow mode,
    a calculation): import and export of both, and how much more ZEPHYR's twin left in the battery."""
    if control is None or not control.shadow:
        return None
    summary = control.engine.twin_summary()
    days = (summary or {}).get("days") or []
    if not days:
        return None
    today = days[-1]

    def kwh(key: str) -> float | None:
        value = today.get(key)
        return None if value is None else round(float(value) / 1000, 3)

    return {
        "day": today.get("day"),
        "import_kwh_current": kwh("import_wh_measured"),
        "import_kwh_zephyr": kwh("import_wh_zephyr"),
        "export_kwh_current": kwh("export_wh_measured"),
        "export_kwh_zephyr": kwh("export_wh_zephyr"),
        "content_diff_kwh": today.get("content_diff_kwh"),
        # OPEN 2.13: grid cost of both, ZEPHYR's corrected for what it left in the battery.
        "cost_eur_current": today.get("cost_eur_measured"),
        "cost_eur_zephyr": today.get("cost_eur_zephyr_corrected", today.get("cost_eur_zephyr")),
        "saving_eur": today.get("saving_eur"),
        "content_value_eur_kwh": today.get("content_value_eur_kwh"),
        "calculated": True,
    }


@websocket_command(
    {
        vol.Required("type"): "zephyr/house/layout",
        vol.Required("floors"): {str: vol.In(["attic", "first", "ground", "shed", "outside"])},
        vol.Optional("hidden", default=list): [str],
    }
)
@require_admin
@async_response
async def ws_house_layout(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Floor per consumer in the house picture, and which consumers are hidden (Instellingen → Huis in beeld)."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.house is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    await entry.runtime_data.house.async_set_layout(msg["floors"], msg["hidden"])
    connection.send_result(msg["id"], {"ok": True})


_POINT = vol.All([vol.Coerce(float)], vol.Length(min=2, max=2))


@websocket_command(
    {
        vol.Required("type"): "zephyr/house/picture",
        vol.Required("custom"): bool,
        vol.Optional("style"): vol.In(["default", "alt", "old", "schema"]),
        vol.Optional("items", default=dict): {str: {vol.Optional("box"): _POINT, vol.Optional("point"): _POINT}},
        vol.Optional("hidden", default=list): [str],
    }
)
@require_admin
@async_response
async def ws_house_picture(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Own picture on or off, and where each item's box and spot go (Instellingen → Apparaten)."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.house is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    await entry.runtime_data.house.async_set_picture(msg["custom"], msg["items"], msg["hidden"], msg.get("style"))
    connection.send_result(msg["id"], entry.runtime_data.house.picture_view())


@websocket_command(
    {
        vol.Required("type"): "zephyr/house/picture/upload",
        vol.Required("data"): str,
        vol.Required("width"): vol.All(int, vol.Range(min=1, max=10000)),
        vol.Required("height"): vol.All(int, vol.Range(min=1, max=10000)),
    }
)
@require_admin
@async_response
async def ws_house_picture_upload(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Upload an own picture (base64; the panel scales it down first). It stays in this Home Assistant."""
    import base64
    import binascii

    entry = _entry(hass)
    if entry is None or entry.runtime_data.house is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    try:
        data = base64.b64decode(msg["data"], validate=True)
        await entry.runtime_data.house.async_set_picture_image(data, msg["width"], msg["height"])
    except (binascii.Error, ValueError) as err:
        connection.send_error(msg["id"], "invalid_picture", str(err))
        return
    connection.send_result(msg["id"], entry.runtime_data.house.picture_view())


@websocket_command({vol.Required("type"): "zephyr/house/picture/delete"})
@require_admin
@async_response
async def ws_house_picture_delete(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove the own picture; the default house returns."""
    entry = _entry(hass)
    if entry is None or entry.runtime_data.house is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    await entry.runtime_data.house.async_clear_picture()
    connection.send_result(msg["id"], entry.runtime_data.house.picture_view())


@websocket_command({vol.Required("type"): "zephyr/stroom"})
@callback
def ws_stroom(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Energy per route and how well the meter stayed at zero, today (screen Stroom)."""
    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], stroom_view(entry))


@websocket_command(
    {
        vol.Required("type"): "zephyr/savings/backfill",
        vol.Optional("clear", default=False): bool,
        vol.Optional("first"): str,
        vol.Optional("charge_entity"): str,
        vol.Optional("discharge_entity"): str,
        vol.Optional("solar_entity"): vol.Any(None, str, [str]),
        vol.Optional("price_entity"): vol.Any(None, str),
        vol.Optional("soc_entity"): vol.Any(None, str),
    }
)
@require_admin
@async_response
async def ws_savings_backfill(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Work out the savings before the cost log from hourly statistics (or remove that again)."""
    from datetime import date as _date

    entry = _entry(hass)
    if entry is None or entry.runtime_data.costs is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    costs = entry.runtime_data.costs
    if msg["clear"]:
        connection.send_result(msg["id"], {"ok": True, "removed": await costs.async_clear_backfill()})
        return
    if not (costs.import_counters and costs.export_counters):
        connection.send_result(msg["id"], {"ok": False, "error": "no_counters"})
        return
    try:
        first = _date.fromisoformat(msg.get("first", ""))
    except ValueError:
        connection.send_result(msg["id"], {"ok": False, "error": "bad_date"})
        return
    entities = {k: msg.get(k) for k in ("charge_entity", "discharge_entity", "solar_entity", "price_entity", "soc_entity")}
    if not entities["charge_entity"] or not entities["discharge_entity"]:
        connection.send_result(msg["id"], {"ok": False, "error": "no_battery_counters"})
        return
    flat = [x for v in entities.values() for x in (v if isinstance(v, list) else [v])]
    missing = [e for e in flat if e and e != "energyzero" and hass.states.get(e) is None]
    if missing:
        connection.send_result(msg["id"], {"ok": False, "error": "entity_missing", "entities": missing})
        return
    capacity = entry.runtime_data.totals().capacity_kwh
    result = await costs.async_backfill(
        first,
        entities["charge_entity"],
        entities["discharge_entity"],
        [entities["solar_entity"]] if isinstance(entities["solar_entity"], str) else list(entities["solar_entity"] or []),
        entities["price_entity"],
        entities["soc_entity"],
        capacity,
    )
    # TOETS-besparing bevinding 11: counters of another Zendure integration (Gielz) are the set's
    # AC exchange, its own PV included: summer days then count that PV as battery.
    from .foreign import _is_zendure

    warnings = []
    if any(_is_zendure(hass, e) for e in (entities["charge_entity"], entities["discharge_entity"]) if e):
        warnings.append("pv_in_battery_counters")
    connection.send_result(
        msg["id"], {"ok": True, **result, "warnings": warnings, "capped_by_soc": bool(entities["soc_entity"] and capacity)}
    )


# --- planned appliances (B36, SPEC-ui-planner §4.1) -------------------------------------


def _appliances(hass: HomeAssistant, connection: ActiveConnection, msg_id: int) -> Any:
    entry = _entry(hass)
    if entry is None or entry.runtime_data.appliances is None:
        connection.send_error(msg_id, "not_loaded", "ZEPHYR is not loaded")
        return None
    return entry.runtime_data.appliances


_HHMM = vol.Match(r"^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$")


@websocket_command(
    {
        vol.Required("type"): "zephyr/appliances/update",
        vol.Required("appliances"): [
            {
                vol.Required("id"): str,
                vol.Optional("name"): str,
                vol.Optional("window_from"): vol.Any("", _HHMM),
                vol.Optional("window_until"): _HHMM,
                vol.Optional("parts"): [vol.In(("morning", "afternoon", "evening", "night"))],
                vol.Optional("after_washer"): bool,
            }
        ],
    }
)
@require_admin
@callback
def ws_appliances_update(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Window and 'after the washing' per appliance from the panel (Instellingen → Apparaten); one reload."""
    from .const import CONF_APPLIANCE_AFTER_WASH, CONF_APPLIANCE_FROM, CONF_APPLIANCE_PARTS, CONF_APPLIANCE_UNTIL, SUBENTRY_APPLIANCE

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    from .const import CONF_APPLIANCE_NAME
    from .core.appliances import name_error

    keys = {"window_from": CONF_APPLIANCE_FROM, "window_until": CONF_APPLIANCE_UNTIL, "after_washer": CONF_APPLIANCE_AFTER_WASH}
    appliances = {k: v for k, v in entry.subentries.items() if v.subentry_type == SUBENTRY_APPLIANCE}
    for item in msg["appliances"]:
        if item["id"] not in appliances:
            connection.send_error(msg["id"], "not_found", f"Unknown appliance {item['id']}")
            return
    # OPDRACHT-naam-apparaten-wijzigen §1: the names after this message, checked before anything changes.
    names = {k: str(v.data.get(CONF_APPLIANCE_NAME) or v.title) for k, v in appliances.items()}
    for item in msg["appliances"]:
        if "name" in item:
            names[item["id"]] = item["name"].strip()
    for item in msg["appliances"]:
        if "name" in item:
            error = name_error(names[item["id"]], [n for k, n in names.items() if k != item["id"]])
            if error is not None:
                connection.send_error(msg["id"], error, f"Name of appliance {item['id']}: {error}")
                return
    changed = 0
    for item in msg["appliances"]:
        subentry = appliances[item["id"]]
        data = dict(subentry.data)
        title = subentry.title
        if "name" in item:
            data[CONF_APPLIANCE_NAME] = title = names[item["id"]]
        for key, conf in keys.items():
            if key not in item:
                continue
            value = item[key]
            if isinstance(value, str) and len(value) == 5:
                value = f"{value}:00"
            if value == "":
                data.pop(conf, None)
            else:
                data[conf] = value
        if item.get("parts"):
            # Parts of the day replace the old window from–until (29-11).
            data[CONF_APPLIANCE_PARTS] = [p for p in ("morning", "afternoon", "evening", "night") if p in item["parts"]]
            data.pop(CONF_APPLIANCE_FROM, None)
            data.pop(CONF_APPLIANCE_UNTIL, None)
        if data != dict(subentry.data) or title != subentry.title:
            hass.config_entries.async_update_subentry(entry, subentry, data=data, title=title)
            changed += 1
    if changed:
        hass.config_entries.async_schedule_reload(entry.entry_id)
    connection.send_result(msg["id"], {"changed": changed, "reload": bool(changed)})


@websocket_command({vol.Required("type"): "zephyr/appliances/remove", vol.Required("appliance_id"): str})
@require_admin
@callback
def ws_appliances_remove(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """OPDRACHT-naam-apparaten-wijzigen §5: remove an appliance (its learned and planned runs go with it); one reload."""
    from .const import SUBENTRY_APPLIANCE

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    # ``appliance_id``: ``id`` is the message number of every websocket message.
    subentry = entry.subentries.get(msg["appliance_id"])
    if subentry is None or subentry.subentry_type != SUBENTRY_APPLIANCE:
        connection.send_error(msg["id"], "not_found", f"Unknown appliance {msg['appliance_id']}")
        return
    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    hass.config_entries.async_schedule_reload(entry.entry_id)
    connection.send_result(msg["id"], {"ok": True})


KEEP_FIELDS: Final = (
    "temperature",
    "heating_limit_c",
    "cooling_limit_c",
    "outdoor_entity",
    "kind",
    "not_from_battery",
    "excluded_modes",
    "energy_entities",
)
"""Fields of a large consumer that keep their stored value when the panel does not send them."""


@websocket_command(
    {
        vol.Required("type"): "zephyr/aircos/update",
        vol.Required("aircos"): [
            {
                vol.Optional("id"): str,
                vol.Optional("name", default=""): str,
                vol.Required("energy_entity"): str,
                vol.Optional("power_entity"): vol.Any(None, str),
                vol.Optional("voltage_entity"): vol.Any(None, str),
                vol.Optional("climate_entity"): vol.Any(None, str),
                vol.Optional("floor"): vol.Any(None, vol.In(["attic", "first", "ground", "shed", "outside"])),
                vol.Optional("temperature"): bool,
                vol.Optional("heating_limit_c"): vol.All(vol.Coerce(float), vol.Range(min=10, max=22)),
                # OPDRACHT-airco-koelgrens: above this it cools.
                vol.Optional("cooling_limit_c"): vol.All(vol.Coerce(float), vol.Range(min=18, max=28)),
                vol.Optional("outdoor_entity"): vol.Any(None, str),
                vol.Optional("kind"): vol.In(["airco", "heat_pump", "ev", "quooker", "other"]),
                vol.Optional("not_from_battery"): bool,
                # OPDRACHT-airco-standen: the modes of this air conditioner (empty = always from the battery).
                vol.Optional("excluded_modes"): [vol.In(HVAC_MODE_CHOICES)],
                vol.Optional("energy_entities"): [str],
            }
        ],
        vol.Optional("weather_entity"): vol.Any(None, str),
    }
)
@require_admin
@callback
def ws_aircos_update(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The list of air conditioners from the panel (Instellingen → Correcties); one reload.
    Airco 1 also goes into the two loose options, so the HA options window shows it."""
    from .const import CONF_EXCLUDED_AIRCOS, CONF_EXCLUDED_CLIMATE, CONF_EXCLUDED_ENERGY, CONF_WEATHER_ENTITY
    from .core.aircos import FIRST_ID, meter_kind
    from .core.control_loads import BY_CONTROL

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    errors: dict[str, str] = {}
    items: list[dict[str, Any]] = []
    used: set[str] = set()
    stored = entry.options.get(CONF_EXCLUDED_AIRCOS)
    previous = {str(i.get("id")): dict(i) for i in stored if isinstance(i, Mapping)} if isinstance(stored, list) else {}
    for index, raw in enumerate(msg["aircos"]):
        ident = FIRST_ID if index == 0 else (raw.get("id") or "")
        if index == 0 and previous.get(str(raw.get("id")), {}).get("by") == BY_CONTROL:
            ident = str(raw.get("id"))  # Z5: a load of ZEPHYR Control keeps its id, also as the first one
        if index > 0 and (not ident or ident in used or ident == FIRST_ID):
            ident = next(
                f"airco_{n}"
                for n in range(2, 100)
                if f"airco_{n}" not in used and f"airco_{n}" not in {str(r.get("id")) for r in msg["aircos"][index + 1 :]}
            )
        used.add(ident)
        # A field the panel does not send keeps its stored value (a panel of before 0.8.246 sends
        # none of the new fields: saving there must not switch them off).
        before = previous.get(ident, {})
        raw = {**{k: before[k] for k in KEEP_FIELDS if k in before and k not in raw}, **raw}
        entity_keys = ("energy_entity", "power_entity", "voltage_entity", "climate_entity", "floor", "outdoor_entity")
        item = {"id": ident, "name": raw.get("name", "")} | {key: raw.get(key) or None for key in entity_keys}
        item["heating_limit_c"] = float(raw.get("heating_limit_c", 16.0))
        item["cooling_limit_c"] = float(raw.get("cooling_limit_c", 22.0))
        item["kind"] = raw.get("kind", "airco")
        # A charge point is never forecast on the outdoor temperature (OPDRACHT-ui-verbruiker-naam-per-soort).
        item["temperature"] = bool(raw.get("temperature")) and item["kind"] not in ("ev", "quooker")
        # Default: an air conditioner and a charge point are not fed from the battery (as before for
        # the air conditioner); a heat pump or other may be.
        item["not_from_battery"] = bool(raw["not_from_battery"]) if "not_from_battery" in raw else item["kind"] in ("airco", "ev")
        if item["kind"] == "airco":
            if "excluded_modes" in raw:
                item["excluded_modes"] = [m for m in HVAC_MODE_CHOICES if m in raw["excluded_modes"]]
            else:
                # Not sent (older panel): as stored, else the shared list when not fed from the battery.
                shared = entry.options.get(CONF_EXCLUDED_MODES, DEFAULT_EXCLUDED_MODES)
                item["excluded_modes"] = list(shared) if item["not_from_battery"] else []
            if item["climate_entity"] and "excluded_modes" in raw:
                item["not_from_battery"] = bool(item["excluded_modes"])  # with a climate the modes are the choice
        extra = [e for e in dict.fromkeys(raw.get("energy_entities") or []) if e and e != item["energy_entity"]]
        item["energy_entities"] = [item["energy_entity"], *extra]
        if item["kind"] != "airco":
            item["climate_entity"] = None  # only an air conditioner has a climate entity and modes
        for n, extra_entity in enumerate(extra):
            if hass.states.get(extra_entity) is None:
                errors[f"{index}.energy_entities.{n + 1}"] = "not_found"
        for key in ("energy_entity", "power_entity", "voltage_entity", "climate_entity", "outdoor_entity"):
            if item[key] and hass.states.get(item[key]) is None:
                errors[f"{index}.{key}"] = "not_found"
        if item["climate_entity"] and not item["climate_entity"].startswith("climate."):
            errors[f"{index}.climate_entity"] = "not_climate"
        meter = hass.states.get(item["power_entity"]) if item["power_entity"] else None
        if meter is not None:
            kind = meter_kind(meter.attributes.get("unit_of_measurement"), meter.attributes.get("device_class"))
            if kind is None:
                errors[f"{index}.power_entity"] = "bad_unit"
            elif kind != "current":
                item["voltage_entity"] = None  # a voltage only goes with a current meter
        if before.get("by"):
            item["by"] = before["by"]  # Z5: registered by ZEPHYR Control (the panel does not send it)
        items.append(item)
    if errors:
        connection.send_result(msg["id"], {"ok": False, "errors": errors})
        return
    weather = msg.get("weather_entity")
    if weather and (not weather.startswith("weather.") or hass.states.get(weather) is None):
        errors["weather_entity"] = "not_weather"
    if errors:
        connection.send_result(msg["id"], {"ok": False, "errors": errors})
        return
    options = dict(entry.options)
    options[CONF_EXCLUDED_AIRCOS] = items
    if "weather_entity" in msg:
        if weather:
            options[CONF_WEATHER_ENTITY] = weather
        else:
            options.pop(CONF_WEATHER_ENTITY, None)
    if items:
        options[CONF_EXCLUDED_ENERGY] = items[0]["energy_entity"]
        if items[0]["climate_entity"]:
            options[CONF_EXCLUDED_CLIMATE] = items[0]["climate_entity"]
        else:
            options.pop(CONF_EXCLUDED_CLIMATE, None)
    else:
        options.pop(CONF_EXCLUDED_ENERGY, None)
        options.pop(CONF_EXCLUDED_CLIMATE, None)
    changed = options != dict(entry.options)
    if changed:
        hass.config_entries.async_update_entry(entry, options=options)
        hass.config_entries.async_schedule_reload(entry.entry_id)
    connection.send_result(msg["id"], {"ok": True, "changed": changed, "reload": changed, "aircos": [i["id"] for i in items]})


@websocket_command({vol.Required("type"): "zephyr/self_use"})
@callback
def ws_self_use(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The own-use measurement (standby against awake at 0 W): can it start, running, last result.
    The panel shows the card only in shadow mode (``shadow``)."""
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], control.self_use_view())


@websocket_command(
    {
        vol.Required("type"): "zephyr/self_use/start",
        vol.Optional("minutes", default=60): vol.All(vol.Coerce(int), vol.Range(min=15, max=120)),
    }
)
@require_admin
@async_response
async def ws_self_use_start(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Start the measurement; only in shadow mode with the mode Standby (``blocked`` says why not)."""
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    blocked = await control.async_self_use_start(msg["minutes"])
    connection.send_result(msg["id"], {"ok": blocked is None, "blocked": blocked, **control.self_use_view()})


@websocket_command({vol.Required("type"): "zephyr/self_use/stop"})
@require_admin
@async_response
async def ws_self_use_stop(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    await control.async_self_use_stop()
    connection.send_result(msg["id"], control.self_use_view())


@websocket_command({vol.Required("type"): "zephyr/small_power"})
@callback
def ws_small_power(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The small-power measurement (OPDRACHT-meting-klein-vermogen): why it cannot start, progress,
    the last runs with their proposal, and the passive count per set."""
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if entry is None or control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], _small_power_view(entry, control))


def _small_power_view(entry: ZephyrConfigEntry, control: Any) -> dict[str, Any]:
    passive = [
        {"set": c.number, "bands": control.small_power.passive_view(key)}
        for key, c in sorted(entry.runtime_data.coordinators.items(), key=lambda kv: kv[1].number)
    ]
    return {**control.small_power.view(), "passive": passive}


@websocket_command({vol.Required("type"): "zephyr/measure_small_power/start"})
@require_admin
@async_response
async def ws_small_power_start(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Start the measurement; only in shadow mode (``refused`` lists why not, with values)."""
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if entry is None or control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    refused = await control.small_power.async_start()
    connection.send_result(msg["id"], {"ok": not refused, "refused": refused, **_small_power_view(entry, control)})


@websocket_command({vol.Required("type"): "zephyr/measure_small_power/stop"})
@require_admin
@async_response
async def ws_small_power_stop(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    entry = _entry(hass)
    control = entry.runtime_data.control if entry is not None else None
    if entry is None or control is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    await control.small_power.async_stop()
    connection.send_result(msg["id"], _small_power_view(entry, control))


@websocket_command({vol.Required("type"): "zephyr/appliances"})
@callback
def ws_appliances(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Appliances, their profiles and the planned runs with the advised start."""
    manager = _appliances(hass, connection, msg["id"])
    if manager is not None:
        connection.send_result(msg["id"], manager.view())


@websocket_command(
    {
        vol.Required("type"): "zephyr/appliances/plan",
        vol.Required("appliance"): str,
        vol.Optional("runs", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=5)),
        vol.Optional("start_after"): cv.datetime,
        vol.Optional("done_before"): cv.datetime,
        vol.Optional("fixed_start"): cv.datetime,
    }
)
@callback
def ws_appliances_plan(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Announce runs, like the button and the action zephyr.plan_appliance."""
    manager = _appliances(hass, connection, msg["id"])
    if manager is None:
        return
    appliance = manager.by_name(msg["appliance"])
    if appliance is None:
        connection.send_error(msg["id"], "not_found", "Unknown appliance")
        return
    tz = dt_util.get_default_time_zone()

    def local(key: str) -> datetime | None:
        value: datetime | None = msg.get(key)
        return None if value is None else (value if value.tzinfo else value.replace(tzinfo=tz))

    manager.plan(
        appliance.id,
        msg["runs"],
        start_after=local("start_after"),
        done_before=local("done_before"),
        fixed_start=local("fixed_start"),
    )
    connection.send_result(msg["id"], manager.view())


@websocket_command(
    {
        vol.Required("type"): "zephyr/appliances/clear",
        vol.Optional("appliance"): str,
        vol.Optional("index"): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
@callback
def ws_appliances_clear(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Remove one planned run (index), all runs of an appliance, or everything."""
    manager = _appliances(hass, connection, msg["id"])
    if manager is None:
        return
    if "index" in msg:
        if not manager.remove(msg["index"]):
            connection.send_error(msg["id"], "not_found", "No planned run at that index")
            return
    elif "appliance" in msg:
        appliance = manager.by_name(msg["appliance"])
        if appliance is None:
            connection.send_error(msg["id"], "not_found", "Unknown appliance")
            return
        manager.clear(appliance.id)
    else:
        manager.clear()
    connection.send_result(msg["id"], manager.view())


@websocket_command({vol.Required("type"): "zephyr/costs/csv", vol.Optional("start"): str, vol.Optional("end"): str})
@async_response
async def ws_costs_csv(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The cost log of a period (default: this month) as CSV text, for a download in the browser.
    The service ``export_costs`` still writes the same file into config/zephyr/ (automations)."""
    from .core.costs import to_csv

    entry = _entry(hass)
    costs = entry.runtime_data.costs if entry is not None else None
    if costs is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    try:
        end = date.fromisoformat(msg["end"]) if msg.get("end") else costs.period("today")[1]
        start = date.fromisoformat(msg["start"]) if msg.get("start") else end.replace(day=1)
    except ValueError:
        connection.send_error(msg["id"], "invalid_format", "start and end are dates (YYYY-MM-DD)")
        return
    if start > end:
        connection.send_error(msg["id"], "invalid_format", "start is after end")
        return
    records = await costs.async_records(start, end)
    connection.send_result(
        msg["id"],
        {"filename": f"zephyr_costs_{start.isoformat()}_{end.isoformat()}.csv", "rows": len(records), "csv": to_csv(records)},
    )


@websocket_command({vol.Required("type"): "zephyr/price_forecast"})
@callback
def ws_price_forecast(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """How good the price forecast is, per source and day ahead (OPDRACHT-prijsverwachting §2.6)."""
    entry = _entry(hass)
    planner = None if entry is None else entry.runtime_data.planner
    if planner is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR or its planner is not loaded")
        return
    connection.send_result(msg["id"], planner.forecast_panel())


@websocket_command({vol.Required("type"): "zephyr/price_sources"})
@async_response
async def ws_price_sources(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Price sources found in HA, checked against EnergyZero, with the recommended one (IDEE-prijsbron-automatisch)."""
    from .price_sources import async_check

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    connection.send_result(msg["id"], await async_check(hass, entry) or await _sources(hass, entry))


async def _sources(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any]:
    from .price_sources import async_sources

    return await async_sources(hass, entry)


def tariff_country(hass: HomeAssistant, options: Mapping[str, Any], table: Any) -> str:
    """OPDRACHT-tarieven-land-netgebied: the stored country, else that of the chosen supplier, else HA's
    country when it is NL or BE, else NL. Installations from before keep working unchanged."""
    from .const import TARIFF_COUNTRIES

    stored = options.get("tariff_country")
    if stored in TARIFF_COUNTRIES:
        return str(stored)
    supplier = options.get("tariff_supplier")
    if table is not None and supplier:
        country = table.supplier_country(supplier)
        if country in TARIFF_COUNTRIES:
            return str(country)
    return hass.config.country if hass.config.country in TARIFF_COUNTRIES else "NL"


def _can_cool(hass: HomeAssistant, climate: str | None) -> bool:
    state = hass.states.get(climate) if climate else None
    return state is not None and "cool" in (state.attributes.get("hvac_modes") or [])


def _curtail_inverters_view(entry: ZephyrConfigEntry) -> list[dict[str, Any]]:
    from .const import CONF_CURTAIL_INVERTERS
    from .core.curtail_inverters import inverters_from_options, roles

    inverters = inverters_from_options(entry.options, CONF_CURTAIL_INVERTERS)
    regulator, _units, _export = roles(inverters)
    return [
        i.as_dict() | {"role": "regulator" if i is regulator else "export_limit" if i.kind == "export_limit" else "unit"} for i in inverters
    ]


@websocket_command(
    {
        vol.Required("type"): "zephyr/curtail/inverters/update",
        vol.Required("inverters"): [
            {
                vol.Optional("id"): str,
                vol.Optional("name", default=""): str,
                vol.Required("kind"): vol.In(["limit", "switch", "export_limit"]),
                vol.Required("entity"): str,
                vol.Optional("rated_w"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=100000))),
            }
        ],
    }
)
@require_admin
@callback
def ws_curtail_inverters_update(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """The inverters ZEPHYR curtails (Instellingen → Zon → Afknijpen); one reload.

    A limit needs a number entity and, for the regulator, its rated power; a switch a switch entity."""
    from .const import CONF_CURTAIL_INVERTERS

    entry = _entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_loaded", "ZEPHYR is not loaded")
        return
    errors: dict[str, str] = {}
    items: list[dict[str, Any]] = []
    used: set[str] = set()
    for index, raw in enumerate(msg["inverters"]):
        ident = raw.get("id") or ""
        if not ident or ident in used:
            ident = next(
                f"inverter_{n}"
                for n in range(1, 100)
                if f"inverter_{n}" not in used and f"inverter_{n}" not in {r.get("id") for r in msg["inverters"]}
            )
        used.add(ident)
        domain = "number" if raw["kind"] == "limit" else "switch"
        entity = raw["entity"]
        if not entity.startswith(f"{domain}."):
            errors[f"{index}.entity"] = f"not_{domain}"
        elif hass.states.get(entity) is None:
            errors[f"{index}.entity"] = "not_found"
        rated = raw.get("rated_w") or None
        if raw["kind"] == "limit" and not rated:
            errors[f"{index}.rated_w"] = "required"  # a % needs the rated power
        items.append({"id": ident, "name": raw.get("name", ""), "kind": raw["kind"], "entity": entity, "rated_w": rated})
    if errors:
        connection.send_result(msg["id"], {"ok": False, "errors": errors})
        return
    options = dict(entry.options)
    changed = options.get(CONF_CURTAIL_INVERTERS) != items
    if items:
        options[CONF_CURTAIL_INVERTERS] = items
    else:
        options.pop(CONF_CURTAIL_INVERTERS, None)
    if changed:
        hass.config_entries.async_update_entry(entry, options=options)
    connection.send_result(msg["id"], {"ok": True, "changed": changed, "reload": changed, "inverters": [i["id"] for i in items]})
