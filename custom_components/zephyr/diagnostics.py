"""Diagnostics download: state of every set, with serial numbers and IP addresses hidden."""

from __future__ import annotations

import dataclasses
import time
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from . import ZephyrConfigEntry
from .const import CONF_COST_IMPORT_COUNTERS, CONF_EXCLUDED_AIRCOS, CONF_HOST, CONF_SERIAL, CONF_SET_NAME
from .coordinator import HISTORY_COLUMNS, unknown_pack_details
from .core.aircos import meter_warnings, shared_with
from .core.control_loads import registered
from .core.settings import Settings

TO_REDACT = {"sn", CONF_SERIAL, CONF_HOST, "serial"}


def _redact_report(raw: dict[str, Any]) -> dict[str, Any]:
    report: dict[str, Any] = async_redact_data(raw, TO_REDACT)
    packs = report.get("packData")
    if isinstance(packs, list):
        # Keep the first letter of pack serials: it identifies the pack type.
        report["packData"] = [
            {**async_redact_data(p, TO_REDACT), "sn_prefix": str(p.get("sn", ""))[:1]}
            for p in raw.get("packData", [])
            if isinstance(p, dict)
        ]
    return report


def _dsmr_version(hass: HomeAssistant, control: Any, counters: Sequence[str] = ()) -> str | None:
    """The DSMR version of the smart meter, if a meter reader reports it (diagnostics).

    Looked for on the device of the P1 sensor, then on the device of the meter counters for the
    cost log (a P1 power sensor may be a template, the counters are the reader's own), and last
    as the one sensor whose id ends in ``dsmr_version`` (none or several: unknown).
    """
    registry = er.async_get(hass)
    sources = [control.p1_entity, *(control.p1_pair or ()), *counters]
    seen: set[str] = set()
    for entity in sources:
        reg = registry.async_get(entity) if entity else None
        if reg is None or reg.device_id is None or reg.device_id in seen:
            continue
        seen.add(reg.device_id)
        for other in er.async_entries_for_device(registry, reg.device_id):
            if "dsmr_version" in other.entity_id or "dsmr_version" in (other.unique_id or ""):
                state = hass.states.get(other.entity_id)
                return None if state is None else state.state
    named = [st for st in hass.states.async_all("sensor") if st.entity_id.endswith("dsmr_version")]
    return named[0].state if len(named) == 1 else None


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any]:
    runtime = entry.runtime_data
    sets: list[dict[str, Any]] = []
    for key, coordinator in runtime.coordinators.items():
        data = coordinator.data
        health = coordinator.health
        sets.append(
            {
                "number": coordinator.number,
                "product": coordinator.product,
                "config": _set_config(entry.subentries[coordinator.subentry_id].data),
                "phase": coordinator.phase,
                "phase_jumps": runtime.control.phase_suggest.view().get(key) if runtime.control is not None else None,
                "online": data.online if data else False,
                "status": data.status.value if data else None,
                "health": {
                    "consecutive_failures": health.consecutive_failures,
                    "offline_episodes": health.episodes_offline,
                    "last_error": health.last_error,
                    # V12: the last episodes as [ago_s, duration_s] (duration None while offline).
                    "episodes": _episodes(health.episodes),
                },
                # M7a: how the sets are driven now (another controller in shadow mode).
                "history": {"columns": list(HISTORY_COLUMNS), "rows": list(coordinator.history)},
                "temp_days": {"columns": ["inv_temp_max_c", "pack_temp_max_c"], "days": dict(coordinator.temp_days)},
                # BEVINDING-firmware-210: fields of firmware 2.0.5+ without a known meaning, per change.
                "new_fields": coordinator.field_watch.view(),
                "shortfall": runtime.control.shortfall_view(key) if runtime.control is not None else None,
                # OPDRACHT-kalibratie-duur-vastleggen: the running own calibration, and the last 20.
                "calibration": runtime.control.set_calibration_watch.view(key) if runtime.control is not None else None,
                "calibration_periods": runtime.control.calibration_periods(key) if runtime.control is not None else [],
                # OPDRACHT-restart-rewrite-en-historie §2.1: ZEPHYR's own limit rewritten after a restart of the set.
                "restart_rewrite_24h": runtime.control.restart_rewrites_24h(key) if runtime.control is not None else 0,
                "small_power_passive": runtime.control.small_power.passive_view(key) if runtime.control is not None else None,
                # Limits, start times (reached after_s), standby; as [ago_s, kind, details].
                "events": _events(coordinator.events),
                "power_limits": coordinator.power_limits(),
                "limit_changed_at": coordinator.limit_changed_at,
                "limit_previous": coordinator.limit_previous,
                "capacity": {
                    "capacity_kwh": data.capacity.capacity_kwh,
                    "unknown_pack_count": len(data.capacity.unknown_packs),
                    "unknown_packs": unknown_pack_details(data.report, data.capacity) if data.report else [],
                }
                if data and data.capacity
                else None,
                "report": _redact_report(dict(data.raw)) if data and data.raw else None,
            }
        )
    control = runtime.control
    control_info: dict[str, Any] | None = None
    if control is not None:
        result = control.result
        shared = shared_with(control.aircos)
        power_shared = control.power_shared_with()
        warnings = meter_warnings(control.aircos)
        settings_now = control.engine.settings
        defaults_now = Settings()
        control_info = {
            "shadow": control.shadow,
            # OPDRACHT-doel-net-instelbaar §4: the grid targets in use; crossed = charging aims higher than delivering.
            "targets": {
                "deliver": settings_now.target_grid_deliver,
                "charge": settings_now.target_grid_charge,
                "default": (settings_now.target_grid_deliver, settings_now.target_grid_charge)
                == (defaults_now.target_grid_deliver, defaults_now.target_grid_charge),
                "crossed": settings_now.target_grid_charge > settings_now.target_grid_deliver,
            },
            "idle_small_24h": control.idle_small.view(time.monotonic()),
            "live_start": control.adopted_view(),
            "live": {
                "since_s": None if control.live_since is None else round(time.monotonic() - control.live_since),
                "blockers": control.live_blockers() if control.shadow else [],
                "writes": {
                    str(control.runtime.coordinators[key].number): w.stats.snapshot(time.monotonic()) for key, w in control.writers.items()
                },
                "test": control.test,
                "tests": list(control.tests),
                "wanted": control.wanted_live,
                "history": list(control.live_history),
            },
            "price": None
            if control.price_entity is None
            else {
                "entity": control.price_entity,
            },
            "p1_entity": control.p1_description,
            "mode": control.engine.mode.value,
            "settings": dataclasses.asdict(control.engine.settings),
            "last": {
                "setpoint": result.setpoint,
                "action": result.action.value,
                "reason": result.reason.code.value,
                "p1_ok": result.p1_ok,
                "p1_interval": result.p1_interval,
            }
            if result
            else None,
            "p1_profile": control.engine.p1_profile_view(time.monotonic())
            | {
                "timestamps": "last_reported",
                **control.p1_gaps_view(time.monotonic()),
                "dsmr_version": _dsmr_version(hass, control, list(entry.options.get(CONF_COST_IMPORT_COUNTERS, []))),
            },
            "pulsing_load": control.engine.pulsing.view(time.monotonic()),
            "p1_filter": {
                "step_holds": control.engine.grid_filter.holds,
                "peak_kwh": round(control.engine.peak_kwh, 4),
                "days": control.peak_days,
            },
            "twin": control.engine.twin_summary(),
            "distributor": _distributor(control),
            # OPDRACHT-max-vermogen-en-netgrens B: limit, cap now, interventions and highest phase current per day.
            "grid_guard": control.engine.grid_guard.view()
            | {
                "current_sensors": sum(1 for e in control.current_entities if e),
                "voltage_sensors": sum(1 for e in control.voltage_entities if e),
            },
            # OPDRACHT-capaciteitstarief: target, running quarter, month peaks and the quarters it acted in.
            "peak": control.engine.peak_view(time.time()),
            "self_use": control.self_use_view(),
            "min_power": control.min_power_view(),
            "small_power": control.small_power.diagnostics(),
            "leftover_stopped": control.leftover_stopped,
            "excluded_load": None
            if control.excluded is None
            else {
                "energy_entity_set": True,
                "climate_entity_set": control.excluded_climate is not None,
                **control.excluded.first.diagnostics(time.monotonic()),
                "excluded_now_w": round(control.engine.excluded_now),
                "total_power_w": round(control.excluded.power(time.monotonic())),
                # OPDRACHT-meerdere-aircos: per air conditioner (entity ids left out, B18).
                "aircos": [
                    {
                        "id": a.id,
                        "climate_entity_set": a.climate_entity is not None,
                        "meter_set": a.power_entity is not None,
                        "voltage_set": a.voltage_entity is not None,
                        "meter_unit_unknown": a.id in control.airco_meter_units,
                        # Shared counter (multi-split): numbers of the other air conditioners, not ids.
                        "shares_meter_with": [str(control.aircos.index(o) + 1) for o in control.aircos if o.id in shared.get(a.id, [])],
                        "meter_warning": warnings.get(a.id),
                        # OPDRACHT-airco-buitenunit-stroom: one outdoor unit, numbers and how it was found.
                        "power_shared_with": [
                            str(control.aircos.index(o) + 1) for o in control.aircos if o.id in power_shared.get(a.id, {}).get("with", [])
                        ],
                        "power_shared_how": power_shared.get(a.id, {}).get("how"),
                        **control.excluded.loads[a.id].diagnostics(time.monotonic()),
                    }
                    for a in control.aircos
                ],
            },
            "counters": {
                runtime.coordinators[key].number: counts
                for key, counts in control.engine.counters(time.monotonic()).items()
                if key in runtime.coordinators
            },
            # OPDRACHT-packstate-flapperen-vol §1: the last packState changes with what went with them.
            "pack_state_timeline": {
                runtime.coordinators[key].number: [
                    {**item, "at": dt_util.utc_from_timestamp(item["at"]).isoformat(timespec="seconds")} for item in items
                ]
                for key, items in control.engine.pack_timelines(time.monotonic(), time.time()).items()
                if key in runtime.coordinators
            },
            "decisions": list(control.log),
            "log": {"since": control.log_file.since, "lines": len(control.log), "from_before_start": control.log_file.restored},
        }
    solar = runtime.solar.diagnostics() if runtime.solar is not None and runtime.solar.enabled else None
    costs = runtime.costs.diagnostics() if runtime.costs is not None else None
    if costs is not None and runtime.costs is not None and runtime.costs.price_entity:
        try:
            costs["price_check"] = await runtime.costs.async_price_check()
        except Exception as err:
            costs["price_check"] = {"error": f"{type(err).__name__}: {err}"}
    planner = runtime.planner.diagnostics() if runtime.planner is not None else None
    from .foreign import foreign_entities

    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "setup": dict(runtime.setup),
        # OPDRACHT-restart-rewrite-en-historie §2.2: what the restore read (rows per set) and the last save.
        "shadow_store": dict(runtime.shadow_store.status) if runtime.shadow_store is not None else None,
        "foreign_entities": foreign_entities(hass, entry.options),
        # Scan #6: set number and the other integration's domain only (B18).
        "sets_elsewhere": runtime.elsewhere.found if runtime.elsewhere is not None else [],
        "prices": _prices_diag(runtime),
        "totals": dataclasses.asdict(runtime.totals()),
        "sets": sets,
        "temperature_use": runtime.temperature_use.diagnostics()
        if runtime.temperature_use is not None and runtime.temperature_use.enabled
        else None,
        "offgrid": runtime.control.offgrid_diagnostics() if runtime.control is not None else None,
        "history_grid": runtime.control.grid_history.view() if runtime.control is not None else None,
        "control": control_info,
        "solar": solar,
        "costs": costs,
        "energy_counters": runtime.energy.diagnostics() if runtime.energy is not None else None,
        "curtail": runtime.curtail.diagnostics() if runtime.curtail is not None else None,
        # MEET-report v2.1.0: gridReverse writes a set did not take (ZEPHYR paused them for an hour).
        "grid_reverse_not_taken": {
            str(runtime.coordinators[key].number): item
            for key, item in (runtime.control.engine.grid_reverse_not_taken.items() if runtime.control is not None else ())
            if key in runtime.coordinators
        },
        "appliances": runtime.appliances.diagnostics() if runtime.appliances is not None else None,
        # SPEC-zephyr-control Z2: flexible loads (ids chosen by the caller, no entity names).
        "flexible": runtime.flexible.response() if getattr(runtime, "flexible", None) is not None else None,
        # Z5: the states Control reported and the loads it registered (ids, no entity names).
        "zephyr_control": {
            "states": runtime.control_states.view() if getattr(runtime, "control_states", None) is not None else {},
            "registered": registered(entry.options.get(CONF_EXCLUDED_AIRCOS)),
        },
        "planner": planner,
    }


def _distributor(control: Any) -> dict[str, Any] | None:
    """M7b in shadow mode: which sets work, adds/removes, start times; sets by number."""
    view: dict[str, Any] | None = control.engine.distributor_view(time.monotonic())
    if view is None:
        return None
    number = {key: str(c.number) for key, c in control.runtime.coordinators.items()}
    now = time.monotonic()
    counters = control.engine.counters(now)
    targets = control.result.targets if control.result is not None else {}
    for key, item in view["sets"].items():
        # M7c §11: per set live what it was asked, what it does, and its flash writes.
        data = control.runtime.coordinators[key].data if key in control.runtime.coordinators else None
        report = data.report if data is not None else None
        item["setpoint"] = targets.get(key)
        item["measured_w"] = None if report is None else round(report.ac_exchange)
        item["flash_24h"] = counters.get(key, {}).get("flash_24h")
    view["live"] = not control.shadow
    view["active"] = [number.get(k, "?") for k in view["active"]]
    view["sets"] = {number.get(k, "?"): v for k, v in view["sets"].items()}
    return view


def _set_config(data: Mapping[str, Any]) -> dict[str, Any]:
    """Subentry data without serial, IP and the own name (B18: a name can be personal)."""
    out = async_redact_data(dict(data), TO_REDACT)
    if out.pop(CONF_SET_NAME, None):
        out["name_set"] = True
    return out


def _events(events: Iterable[list[Any]]) -> list[list[Any]]:
    now = time.monotonic()
    return [[round(now - at, 1), kind, details] for at, kind, details in events]


def _episodes(episodes: list[list[float | None]]) -> list[list[float | None]]:
    now = time.monotonic()
    out: list[list[float | None]] = []
    for start, end in episodes:
        if start is None:
            continue
        out.append([round(now - start), None if end is None else round(end - start)])
    return out


def _prices_diag(runtime: Any) -> dict[str, Any] | None:
    """Price diagnostics, with a supplier's sensor: its prices ahead and ``supplier_check``."""
    out = runtime.prices.diagnostics() if runtime.prices is not None else None
    ahead = getattr(runtime, "supplier_ahead", None)
    if ahead is None:
        return out
    supplier = ahead.diagnostics()
    out = dict(out or {})
    out["supplier_check"] = supplier.pop("supplier_check")
    out["supplier"] = supplier
    return out
