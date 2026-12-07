"""Prices from the Nord Pool integration of Home Assistant itself (not only the HACS one).

ZEPHYR reads the day's prices from the price sensor's ``raw_today`` / ``raw_tomorrow``
attributes, as the Nord Pool custom integration (HACS) gives them. The Nord Pool integration
that ships with Home Assistant has no such attributes; its prices come from the action
``nordpool.get_prices_for_date`` (bare market price per MWh). For a price sensor of that
integration, :class:`CoreNordPool` fetches today and tomorrow and :func:`price_state`
adds them to the sensor's state as ``raw_today`` / ``raw_tomorrow`` (€/kWh), so every reader
keeps working unchanged.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import Any, Final

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN, LOGGER

NORDPOOL: Final = "nordpool"
REFRESH: Final = timedelta(minutes=15)
"""How often a missing day is asked for (tomorrow appears around 13:00)."""
_CACHE: Final = "core_nordpool"


def core_nordpool(hass: HomeAssistant, entity: str | None) -> tuple[str, str] | None:
    """(config entry, area) when ``entity`` is a price sensor of HA's own Nord Pool integration."""
    if not entity:
        return None
    state = hass.states.get(entity)
    if state is not None and "raw_today" in state.attributes:
        return None  # the HACS integration (same domain): it has the prices itself
    reg = er.async_get(hass).async_get(entity)
    if reg is None or reg.platform != NORDPOOL or reg.config_entry_id is None or "-" not in (reg.unique_id or ""):
        return None
    return reg.config_entry_id, reg.unique_id.split("-", 1)[0]


ENERGYZERO: Final = "energyzero"


def action_source(hass: HomeAssistant, entity: str | None) -> tuple[str, str, str | None] | None:
    """(integration, config entry, area) of a price sensor whose day prices come from an action.

    HA's own Nord Pool (current price per area) and EnergyZero (any of its sensors: the action
    gives the bare market price per quarter, the sensors themselves include VAT).
    """
    nordpool = core_nordpool(hass, entity)
    if nordpool is not None:
        return NORDPOOL, nordpool[0], nordpool[1]
    if not entity:
        return None
    reg = er.async_get(hass).async_get(entity)
    if reg is not None and reg.platform == ENERGYZERO and reg.config_entry_id is not None:
        return ENERGYZERO, reg.config_entry_id, None
    return None


def raw_from_energyzero(response: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """EnergyZero's action answer as ``raw_today`` items (€/kWh): the first list of periods with
    ``price``, ``start`` and ``end`` (``start`` inclusive, ``end`` exclusive)."""

    def periods(value: Any) -> list[Any] | None:
        if isinstance(value, list) and value and all(isinstance(v, Mapping) and "price" in v for v in value):
            return value
        if isinstance(value, Mapping):
            for inner in value.values():
                found = periods(inner)
                if found is not None:
                    return found
        return None

    out: list[dict[str, Any]] = []
    for item in periods(response) or []:
        start = item.get("start") or item.get("timestamp")
        if item.get("price") is None or start is None or item.get("end") is None:
            continue
        out.append({"start": str(start), "end": str(item["end"]), "value": round(float(item["price"]), 6)})
    return out


async def async_fetch_day(hass: HomeAssistant, source: tuple[str, str, str | None], day: date) -> list[dict[str, Any]]:
    """The bare market prices of ``day`` from the source's action; raises when it fails."""
    kind, entry_id, area = source
    if kind == ENERGYZERO:
        start = datetime.combine(day, datetime.min.time())
        response = await hass.services.async_call(
            ENERGYZERO,
            "get_energy_prices",
            {
                "config_entry": entry_id,
                "incl_vat": False,
                "price_type": "market",
                "interval": "quarter",
                "start": start.strftime("%Y-%m-%d %H:%M:%S"),
                "end": (start + timedelta(days=1) - timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S"),
            },
            blocking=True,
            return_response=True,
        )
        return raw_from_energyzero(response)
    response = await hass.services.async_call(
        NORDPOOL,
        "get_prices_for_date",
        {"config_entry": entry_id, "date": day, "areas": [area]},
        blocking=True,
        return_response=True,
    )
    return raw_from_response(response, area or "")


def _days(hass: HomeAssistant, entity: str) -> dict[str, list[dict[str, Any]]] | None:
    cache: dict[str, dict[str, list[dict[str, Any]]]] = hass.data.get(DOMAIN, {}).get(_CACHE, {})
    return cache.get(entity)


def entsoe_raw(attributes: Mapping[str, Any], today: date) -> dict[str, Any] | None:
    """The ENTSO-e integration's sensor (``prices`` / ``prices_today`` / ``prices_tomorrow`` with
    ``{time, price}``, €/kWh; seen 4-12) as ``raw_today``/``raw_tomorrow``. None for another sensor."""
    from .core.price_window import parse_time_price

    items = attributes.get("prices")
    if not isinstance(items, list) or not items or not isinstance(items[0], Mapping) or "time" not in items[0]:
        items = [*(attributes.get("prices_today") or []), *(attributes.get("prices_tomorrow") or [])]
        if not items or not isinstance(items[0], Mapping) or "time" not in items[0]:
            return None
    else:
        # ``prices`` holds what the integration keeps (by its mode); add today and tomorrow anyway.
        items = [*items, *(attributes.get("prices_today") or []), *(attributes.get("prices_tomorrow") or [])]
    days: dict[str, dict[str, dict[str, Any]]] = {}
    for slot in parse_time_price(items):
        day = dt_util.as_local(slot.start).date().isoformat()
        days.setdefault(day, {})[slot.start.isoformat()] = {
            "start": slot.start.isoformat(),
            "end": slot.end.isoformat(),
            "value": slot.price,
        }
    return {
        "raw_today": list(days.get(today.isoformat(), {}).values()),
        "raw_tomorrow": list(days.get((today + timedelta(days=1)).isoformat(), {}).values()),
    }


_ALL_IN: dict[str, Callable[[date], Any]] = {}
"""Price sensors that are already all-in (``price_all_in``): entity → the day's ``Tariffs``."""


def set_all_in(entity: str | None, tariffs_for: Callable[[date], Any] | None) -> Callable[[], None]:
    """Mark ``entity`` as an all-in price (OPDRACHT-prijsbron-all-in-dubbel §3b); returns the undo."""
    if not entity or tariffs_for is None:
        return lambda: None
    _ALL_IN[entity] = tariffs_for

    def undo() -> None:
        if _ALL_IN.get(entity) is tariffs_for:
            _ALL_IN.pop(entity, None)

    return undo


def is_all_in(entity: str | None) -> bool:
    return bool(entity) and entity in _ALL_IN


def bare_from_all_in(value: float, tariffs: Any) -> float:
    """The market price whose all-in import price (``tariffs.buy``) is ``value`` (€/kWh).

    The import price is linear in the market price (margin, energy tax, VAT; in Belgium the
    factor too), so two points give the inverse. A fixed contract has no market: unchanged."""
    if getattr(tariffs, "fixed", None) is not None:
        return value
    b0 = float(tariffs.buy(0.0))
    slope = float(tariffs.buy(1.0)) - b0
    if abs(slope) < 1e-9:
        return value
    return (value - b0) / slope


def _bare_items(items: Any, factor: float, tariffs_for: Callable[[date], Any], cache: dict[date, Any]) -> Any:
    if not isinstance(items, list):
        return items
    out: list[Any] = []
    for item in items:
        if not isinstance(item, Mapping) or item.get("value") is None:
            out.append(item)
            continue
        start = item.get("start")
        when = start if isinstance(start, datetime) else dt_util.parse_datetime(str(start)) if start else None
        day = dt_util.as_local(when).date() if when is not None else dt_util.now().date()
        if day not in cache:
            cache[day] = tariffs_for(day)
        try:
            bare = bare_from_all_in(float(item["value"]) * factor, cache[day]) / factor
        except (TypeError, ValueError):
            out.append(item)
            continue
        out.append({**item, "value": round(bare, 6)})
    return out


def _as_bare(state: State, tariffs_for: Callable[[date], Any]) -> State:
    """An all-in sensor's state and day prices turned back into the market price (same unit)."""
    from .core.forecast_plan import unit_factor

    attrs = dict(state.attributes)
    factor = unit_factor(attrs) or 1.0
    cache: dict[date, Any] = {}
    for key in ("raw_today", "raw_tomorrow"):
        if key in attrs:
            attrs[key] = _bare_items(attrs[key], factor, tariffs_for, cache)
    value = state.state
    try:
        today = dt_util.now().date()
        cache.setdefault(today, tariffs_for(today))
        value = str(round(bare_from_all_in(float(state.state) * factor, cache[today]) / factor, 6))
    except (TypeError, ValueError):
        pass
    attrs["all_in_sensor"] = state.state
    return State(state.entity_id, value, attrs, state.last_changed, state.last_updated)


_AHEAD: dict[str, Any] = {}
"""A supplier's sensor (all-in, no prices ahead) → its ``SupplierAhead`` (EnergyZero)."""


def set_supplier(entity: str | None, ahead: Any) -> Callable[[], None]:
    """Mark ``entity`` as a supplier's sensor with prices ahead from ``ahead``; returns the undo."""
    if not entity or ahead is None:
        return lambda: None
    _AHEAD[entity] = ahead

    def undo() -> None:
        if _AHEAD.get(entity) is ahead:
            _AHEAD.pop(entity, None)

    return undo


def supplier_ahead(entity: str | None) -> Any:
    return _AHEAD.get(entity) if entity else None


def _supplier_state(state: State, ahead: Any) -> State:
    """A supplier's sensor as a market source: now = the sensor turned back with its tariffs, ahead =
    the supplier's own prices (Tibber) or EnergyZero. The current slot always comes from the sensor."""
    from .core.forecast_plan import unit_factor

    attrs = dict(state.attributes)
    factor = unit_factor(attrs) or 1.0
    now = dt_util.now()
    today = now.date()
    market_ahead = ahead.market()
    raw_today = ahead.raw(today, factor, market_ahead)
    raw_tomorrow = ahead.raw(today + timedelta(days=1), factor, market_ahead)
    value = state.state
    try:
        market = bare_from_all_in(float(state.state) * factor, ahead.tariffs_for(today))
        value = str(round(market / factor, 6))
        for item in raw_today:
            if item["start"] <= now < item["end"]:
                item["value"] = round(market / factor, 6)
    except (TypeError, ValueError):
        pass
    attrs.update(
        {
            "raw_today": raw_today,
            "raw_tomorrow": raw_tomorrow,
            "all_in_sensor": state.state,
            "supplier": True,
            "ahead": ahead.ahead_source(now),
        }
    )
    return State(state.entity_id, value, attrs, state.last_changed, state.last_updated)


def price_state(hass: HomeAssistant, entity: str | None) -> State | None:
    """The price sensor's state as the bare market price: with ``raw_today``/``raw_tomorrow`` added
    for HA's own Nord Pool and the ENTSO-e integration, an all-in sensor turned back, and a
    supplier's sensor completed with EnergyZero's prices ahead."""
    ahead = supplier_ahead(entity)
    if ahead is not None:
        raw = hass.states.get(entity) if entity else None
        return None if raw is None else _supplier_state(raw, ahead)
    state = _price_state(hass, entity)
    tariffs_for = _ALL_IN.get(entity) if entity else None
    if state is None or tariffs_for is None:
        return state
    return _as_bare(state, tariffs_for)


def _price_state(hass: HomeAssistant, entity: str | None) -> State | None:
    state = hass.states.get(entity) if entity else None
    if state is None or entity is None or "raw_today" in state.attributes:
        return state
    entsoe = entsoe_raw(state.attributes, dt_util.now().date())
    if entsoe is not None:
        return State(state.entity_id, state.state, {**state.attributes, **entsoe}, state.last_changed, state.last_updated)
    days = _days(hass, entity)
    if not days:
        return state
    today = dt_util.now().date()
    extra = {
        "raw_today": days.get(today.isoformat(), []),
        "raw_tomorrow": days.get((today + timedelta(days=1)).isoformat(), []),
        "unit": "EUR/kWh",
        "price_in_cents": False,
    }
    return State(state.entity_id, state.state, {**state.attributes, **extra}, state.last_changed, state.last_updated)


def raw_from_response(response: Mapping[str, Any] | None, area: str) -> list[dict[str, Any]]:
    """The action's answer (``{area: [{start, end, price}]}``, per MWh) as ``raw_today`` items in €/kWh."""
    out: list[dict[str, Any]] = []
    for item in (response or {}).get(area) or []:
        if not isinstance(item, Mapping) or item.get("price") is None:
            continue
        out.append({"start": item["start"], "end": item["end"], "value": round(float(item["price"]) / 1000, 6)})
    return out


class CoreNordPool:
    """Fetches today and tomorrow from HA's own Nord Pool integration for one price sensor."""

    def __init__(self, hass: HomeAssistant, entity: str | None, on_new: Callable[[], None]) -> None:
        self.hass = hass
        self.entity = entity
        self._on_new = on_new
        self.source: tuple[str, str, str | None] | None = None
        self.last_error: str | None = None
        self._asked: datetime | None = None

    async def async_start(self) -> Callable[[], None]:
        self.source = action_source(self.hass, self.entity)
        if self.source is None or self.entity is None:
            return lambda: None
        self.hass.data.setdefault(DOMAIN, {}).setdefault(_CACHE, {}).setdefault(self.entity, {})
        await self.async_fetch()
        unsubs = [
            async_track_time_interval(self.hass, self._on_interval, REFRESH),
            # Nord Pool may load after ZEPHYR: ask again when its sensor comes (or updates).
            async_track_state_change_event(self.hass, [self.entity], self._on_sensor),
        ]

        def stop() -> None:
            for unsub in unsubs:
                unsub()
            self.hass.data.get(DOMAIN, {}).get(_CACHE, {}).pop(self.entity, None)

        return stop

    @callback
    def _on_sensor(self, _event: Event[EventStateChangedData]) -> None:
        days = _days(self.hass, self.entity) if self.entity else None
        today = dt_util.now().date().isoformat()
        now = dt_util.utcnow()
        if days is not None and not days.get(today) and (self._asked is None or now - self._asked >= timedelta(minutes=1)):
            self._asked = now
            self.hass.async_create_task(self.async_fetch(), "zephyr: Nord Pool prices")

    @callback
    def _on_interval(self, _now: datetime) -> None:
        self.hass.async_create_task(self.async_fetch(), "zephyr: Nord Pool prices")

    async def async_fetch(self) -> None:
        """Ask for every day of today and tomorrow that is not known yet."""
        if self.source is None or self.entity is None:
            return
        days = _days(self.hass, self.entity)
        if days is None:
            return
        today = dt_util.now().date()
        new = False
        for day in (today, today + timedelta(days=1)):
            if days.get(day.isoformat()):
                continue
            items = await self._fetch_day(self.source, day)
            if items:
                days[day.isoformat()] = items
                new = True
        for old in [d for d in days if d < (today - timedelta(days=1)).isoformat()]:
            del days[old]
        if new:
            self._on_new()

    async def _fetch_day(self, source: tuple[str, str, str | None], day: date) -> list[dict[str, Any]]:
        try:
            items = await async_fetch_day(self.hass, source, day)
        except Exception as err:  # tomorrow is not published yet, or the service is away
            self.last_error = f"{day}: {err}"
            LOGGER.debug("%s prices for %s: %s", source[0], day, err)
            return []
        self.last_error = None
        return items

    def diagnostics(self) -> dict[str, Any]:
        days = _days(self.hass, self.entity) if self.entity else None
        return {
            "core_nordpool": self.source is not None and self.source[0] == NORDPOOL,
            "action_source": None if self.source is None else self.source[0],
            "area": None if self.source is None else self.source[2],
            "days": {day: len(items) for day, items in (days or {}).items()},
            "last_error": self.last_error,
        }
