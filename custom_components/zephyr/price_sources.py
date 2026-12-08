"""Price sources in Home Assistant: find them, check them, recommend one (IDEE-prijsbron-automatisch).

ZEPHYR needs the bare day-ahead price per kWh. This module looks in the entity registry for
sensors of known price integrations (by platform, not by name), reads a day of prices from the
ones ZEPHYR can read, and checks them against EnergyZero's bare prices (``core/price_source``).
Integrations of suppliers (all-in prices) are listed but not offered as a source: later they can
check ZEPHYR's own all-in price.

Readable now: Nord Pool from HACS (``raw_today``), Nord Pool of HA itself (its action), ENTSO-E
from HACS (its sensor with ``prices``) and EnergyZero. Listed but not readable yet: easyEnergy.

Only what the integrations show in a running HA is used (their sensors and actions), never
their code (clean room). A repair issue says when the chosen sensor is not the bare price.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.util import dt as dt_util

from .const import CONF_PRICE_ALL_IN, CONF_PRICE_ENTITY, DOMAIN, LOGGER
from .core.forecast_plan import market_slots
from .core.price_source import BARE, UNKNOWN, Verdict, classify, hourly, resolution_minutes
from .prices import ENERGYZERO, NORDPOOL, async_fetch_day, entsoe_raw, price_state, raw_from_response

if TYPE_CHECKING:
    from . import ZephyrConfigEntry

ISSUE_NOT_BARE: Final = "price_source_not_bare"
MARKET: Final = {NORDPOOL: "Nord Pool", "entsoe": "ENTSO-E", "energyzero": "EnergyZero", "easyenergy": "easyEnergy"}
"""Integrations with the bare market price."""
SUPPLIERS: Final = {
    "tibber": "Tibber",
    "zonneplan_one": "Zonneplan",
    "zonneplan": "Zonneplan",
    "frank_energie": "Frank Energie",
    "energievanons": "Energie VanOns",
    "essent": "Essent",
    "mijndomein_energie": "Mijndomein Energie",
    "zondergas": "ZonderGas",
}
"""Integrations of suppliers (all-in prices). A valid source: the price of now comes from the sensor,
the prices ahead from EnergyZero with the supplier's tariffs (OPDRACHT-prijsbron-all-in-dubbel, new decision)."""
TABLE_SUPPLIER: Final = {
    "tibber": "tibber",
    "zonneplan_one": "zonneplan",
    "zonneplan": "zonneplan",
    "frank_energie": "frank_energie",
    "energievanons": "energie_vanons",
    "essent": "essent",
}
"""Supplier integration → the supplier in the tariff table (the others are not in it)."""
ENTSOE: Final = "entsoe"
ISSUE_SUPPLIER: Final = "price_source_supplier"
"""Issue of 0.8.x (#422) that replaced a supplier's sensor; removed at the start."""
ORDER: Final = ("nordpool_hacs", "nordpool_core", "entsoe", "energyzero")
_REFERENCE: Final = "price_reference"


def is_supplier(hass: HomeAssistant, entity: Any) -> bool:
    """Is ``entity`` a sensor of a supplier's integration (an all-in price, not the market)?"""
    if not isinstance(entity, str) or not entity:
        return False
    reg = er.async_get(hass).async_get(entity)
    return reg is not None and reg.platform in SUPPLIERS


def supplier_platform(hass: HomeAssistant, entity: Any) -> str | None:
    """The supplier integration of ``entity`` (``tibber`` …), or None."""
    if not isinstance(entity, str) or not entity:
        return None
    reg = er.async_get(hass).async_get(entity)
    return reg.platform if reg is not None and reg.platform in SUPPLIERS else None


def table_supplier(hass: HomeAssistant, entity: Any) -> str | None:
    """The tariff-table supplier of a supplier's sensor (Tibber → ``tibber``), or None."""
    platform = supplier_platform(hass, entity)
    return TABLE_SUPPLIER.get(platform) if platform else None


async def _reference(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[datetime, float]:
    """EnergyZero's bare prices per hour of today, once per day."""
    today = dt_util.now().date()
    cache: dict[str, Any] = hass.data.setdefault(DOMAIN, {}).setdefault(_REFERENCE, {})
    if cache.get("day") == today.isoformat() and cache.get("prices"):
        return dict(cache["prices"])
    costs = entry.runtime_data.costs
    if costs is None:
        return {}
    prices, _failed = await costs._energyzero(today, today + timedelta(days=1), dt_util.get_default_time_zone())
    if prices:
        cache.update({"day": today.isoformat(), "prices": prices})
    return prices


async def _core_today(hass: HomeAssistant, config_entry: str, area: str) -> list[tuple[datetime, float]]:
    """Today's prices from HA's own Nord Pool (its action), €/kWh."""
    try:
        response = await hass.services.async_call(
            NORDPOOL,
            "get_prices_for_date",
            {"config_entry": config_entry, "date": dt_util.now().date().isoformat(), "areas": area},
            blocking=True,
            return_response=True,
        )
    except Exception as err:  # an integration that does not answer: not a usable source now
        LOGGER.debug("Nord Pool prices for the source check not available: %s", err)
        return []
    return [(s.start, s.price) for s in market_slots({"raw_today": raw_from_response(response, area), "unit": "EUR/kWh"})]


def _energyzero_sensor(registry: er.EntityRegistry, config_entry: str) -> str | None:
    """The sensor that stands for EnergyZero in the list: its current market price, else the first."""
    sensors = sorted(e.entity_id for e in registry.entities.values() if e.config_entry_id == config_entry and e.domain == "sensor")
    market = [s for s in sensors if "market" in s and "current" in s] or [s for s in sensors if "market" in s]
    chosen = market or sensors
    return chosen[0] if chosen else None


def _today(slots: list[tuple[datetime, float]]) -> list[tuple[datetime, float]]:
    today = dt_util.now().date()
    return [(start, price) for start, price in slots if dt_util.as_local(start).date() == today]


async def async_sources(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any]:
    """All price sources found, checked, with the one ZEPHYR recommends."""
    registry = er.async_get(hass)
    current = entry.options.get(CONF_PRICE_ENTITY)
    # Core 0.12 (P5b): Belgium needs the Belgian day-ahead price (Nord Pool area BE, ENTSO-E
    # zone BE); EnergyZero and the check against it are Dutch only.
    from .websocket_api import tariff_country

    runtime = getattr(entry, "runtime_data", None)
    tariffs = runtime.tariffs if runtime is not None else None
    country = tariff_country(hass, entry.options, tariffs.table if tariffs is not None else None)
    reference: dict[datetime, float] | None = None
    candidates: list[dict[str, Any]] = []
    listed: set[tuple[str, str | None]] = set()
    for reg in list(registry.entities.values()):
        if reg.domain != "sensor" or reg.disabled_by is not None:
            continue
        platform = reg.platform
        state = hass.states.get(reg.entity_id)
        item: dict[str, Any] = {"entity": reg.entity_id, "name": state.name if state is not None else reg.entity_id}
        slots: list[tuple[datetime, float]] | None = None
        if platform == NORDPOOL and state is not None and "raw_today" in state.attributes:
            item.update({"integration": "Nord Pool (Marketplace)", "kind": "nordpool_hacs", "readable": True})
            currency = state.attributes.get("currency")
            if currency is not None and str(currency).upper() != "EUR":
                item.update({"readable": False, "reason": "currency"})
            else:
                slots = [(s.start, s.price) for s in market_slots(state.attributes)]
        elif platform == NORDPOOL and (reg.unique_id or "").endswith("-current_price") and reg.config_entry_id:
            item.update({"integration": "Nord Pool", "kind": "nordpool_core", "readable": True})
            area = reg.unique_id.split("-", 1)[0]
            item["area"] = area
            if reg.entity_id == current and (shown := price_state(hass, current)) is not None and "raw_today" in shown.attributes:
                slots = [(s.start, s.price) for s in market_slots(shown.attributes)]
            else:
                slots = await _core_today(hass, reg.config_entry_id, area)
        elif platform == ENERGYZERO and country != "NL":
            item.update({"integration": "EnergyZero", "kind": "energyzero", "readable": False, "reason": "country"})
            slots = None
        elif platform == ENERGYZERO and reg.config_entry_id:
            key: tuple[str, str | None] = (platform, reg.config_entry_id)
            ours = _energyzero_sensor(registry, reg.config_entry_id)
            if key in listed or reg.entity_id != ours:
                continue  # one line per integration: its market price sensor
            listed.add(key)
            item.update({"integration": "EnergyZero", "kind": "energyzero", "readable": True})
            try:
                raw = await async_fetch_day(hass, (ENERGYZERO, reg.config_entry_id, None), dt_util.now().date())
            except Exception as err:  # an older EnergyZero without quarters, or away
                LOGGER.debug("EnergyZero prices for the source check not available: %s", err)
                raw = []
            slots = [(s.start, s.price) for s in market_slots({"raw_today": raw, "unit": "EUR/kWh"})]
        elif platform == ENTSOE and state is not None and (entsoe := entsoe_raw(state.attributes, dt_util.now().date())) is not None:
            # 4-12: the ENTSO-e integration's sensor with all prices (``prices``, {time, price}, €/kWh).
            item.update({"integration": "ENTSO-E", "kind": "entsoe", "readable": True})
            slots = [(s.start, s.price) for s in market_slots({**state.attributes, **entsoe})]
        elif platform == ENTSOE:
            continue  # its other sensors (lowest, highest, now): one line for the integration
        elif platform in MARKET or platform in SUPPLIERS:
            key = (platform, reg.config_entry_id)
            if key in listed:
                continue  # one line per integration
            listed.add(key)
            supplier = platform in SUPPLIERS
            item.update(
                {
                    "integration": SUPPLIERS.get(platform) or MARKET.get(platform),
                    "kind": "supplier" if supplier else platform,
                    "readable": False,  # never recommended: the market sources come first
                    "reason": "supplier_all_in" if supplier else "not_supported_yet",
                }
            )
            if supplier:
                # A valid source all the same: now from the sensor, ahead from EnergyZero.
                item.update({"selectable": True, "supplier": TABLE_SUPPLIER.get(platform), "ahead": "energyzero"})
        else:
            continue
        if item.get("area") is not None and str(item["area"]).upper() != country:
            item["wrong_area"] = True  # e.g. Nord Pool NL with Belgian tariffs
        if slots is not None:
            today = _today(slots)
            item["resolution_minutes"] = resolution_minutes(start for start, _ in today)
            if country == "NL" and reference is None:
                reference = await _reference(hass, entry)
            verdict = classify(hourly(today), reference) if today and reference is not None else Verdict(UNKNOWN, 0)
            item["check"] = verdict.as_dict()
            item["status"] = verdict.status
        candidates.append(item)

    def rank(item: dict[str, Any]) -> tuple[int, int, int, str]:
        kind = item.get("kind")
        order = ORDER.index(kind) if kind in ORDER else len(ORDER)
        return (1 if item.get("wrong_area") else 0, 0 if item.get("status") == BARE else 1, order, item["entity"])

    readable = sorted((c for c in candidates if c.get("readable")), key=rank)
    recommended = next((c["entity"] for c in readable if c.get("status") == BARE and not c.get("wrong_area")), None)
    if recommended is None:
        recommended = next((c["entity"] for c in readable if c.get("status") == UNKNOWN and not c.get("wrong_area")), None)
    others = [c for c in candidates if not c.get("readable")]
    return {"current": current, "recommended": recommended, "candidates": [*readable, *others], "country": country}


async def async_check(hass: HomeAssistant, entry: ZephyrConfigEntry) -> dict[str, Any] | None:
    """Repair issue when the chosen price sensor is not the bare price (VAT, markup, cents)."""
    current = entry.options.get(CONF_PRICE_ENTITY)
    if not current:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_NOT_BARE)
        return None
    if is_supplier(hass, current):
        ir.async_delete_issue(hass, DOMAIN, ISSUE_NOT_BARE)  # all-in by design: ZEPHYR takes it as such
        return None
    if entry.options.get(CONF_PRICE_ALL_IN):
        # Marked all-in by the user: ZEPHYR turns it back into the market price, nothing counts twice.
        ir.async_delete_issue(hass, DOMAIN, ISSUE_NOT_BARE)
        return None
    found = await async_sources(hass, entry)
    item = next((c for c in found["candidates"] if c["entity"] == current), None)
    status = item.get("status") if item is not None else None
    if status in (None, BARE, UNKNOWN):
        ir.async_delete_issue(hass, DOMAIN, ISSUE_NOT_BARE)
    else:
        suggestion = found["recommended"] if found["recommended"] != current else None
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE_NOT_BARE,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_NOT_BARE,
            translation_placeholders={"entity": current, "reason": str(status), "suggestion": suggestion or "-"},
        )
    return found


@callback
def async_schedule(hass: HomeAssistant, entry: ZephyrConfigEntry) -> list[Any]:
    """Check two minutes after the start, and daily after the new prices (14:05)."""

    async def run(_now: Any = None) -> None:
        try:
            await async_check(hass, entry)
        except Exception:  # a check must never stop ZEPHYR
            LOGGER.exception("Price source check failed")

    for key in (ISSUE_SUPPLIER, f"{ISSUE_SUPPLIER}_none"):
        ir.async_delete_issue(hass, DOMAIN, key)  # #422 replaced a supplier's sensor; it is a valid source now
    return [
        async_call_later(hass, 120, run),
        async_track_time_change(hass, run, hour=14, minute=5, second=0),
        lambda: ir.async_delete_issue(hass, DOMAIN, ISSUE_NOT_BARE),
    ]
