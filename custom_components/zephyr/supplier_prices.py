"""A supplier's all-in price sensor (Tibber, Zonneplan …) as the price source.

OPDRACHT-prijsbron-all-in-dubbel, new decision: the price of now is the sensor's state, all-in.
Such a sensor has no prices ahead. For Tibber ZEPHYR asks the integration (``tibber.get_prices``:
the supplier's own all-in prices); for other suppliers, or a day Tibber does not have yet, it
fetches the market prices from EnergyZero and works them out with the supplier's tariff table.
Per quarter the sensor is set beside EnergyZero + table: a check in the diagnostics, no correction.

Internally everything is kept as the bare market price (an all-in price is turned back with the
day's tariffs), so the planner, the costs and *Nu* do the same sums as for a bare source.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import LOGGER

REFRESH_MINUTES: Final = (3, 33)
"""Ask at these minutes when a day is missing (tomorrow's prices come in the afternoon)."""
TOMORROW_FROM_HOUR: Final = 12
CHECK_MINUTES: Final = (7, 22, 37, 52)
"""Halfway each quarter: the sensor has moved on to the quarter by then."""
CHECK_DAYS: Final = 14
FAIL_PAUSE: Final = timedelta(minutes=25)
TIBBER: Final = "tibber"
ENERGYZERO: Final = "energyzero"
MATCH_EUR: Final = 0.0005
"""A Tibber home whose price of now is the sensor's (within 0.05 ct) is the sensor's home."""


def _utc_quarter(moment: datetime) -> datetime:
    moment = moment.astimezone(UTC)
    return moment.replace(minute=moment.minute - moment.minute % 15, second=0, microsecond=0)


def _steps(starts: list[datetime]) -> dict[datetime, int]:
    """Minutes per price (to the next start; the last gets the smallest gap, at most 60)."""
    ordered = sorted(starts)
    gaps = [int((b - a).total_seconds() // 60) for a, b in itertools.pairwise(ordered)]
    smallest = min([g for g in gaps if g > 0] or [60])
    out: dict[datetime, int] = {}
    for i, start in enumerate(ordered):
        gap = gaps[i] if i < len(gaps) else smallest
        out[start] = gap if gap in (15, 30, 60) else smallest
    return out


def tibber_homes(response: Any) -> dict[str, dict[datetime, float]]:
    """``tibber.get_prices`` answer → home → start (UTC) → all-in price; anything odd is skipped."""
    prices = response.get("prices") if isinstance(response, Mapping) else None
    out: dict[str, dict[datetime, float]] = {}
    if not isinstance(prices, Mapping):
        return out
    for home, rows in prices.items():
        found: dict[datetime, float] = {}
        for row in rows if isinstance(rows, list) else []:
            try:
                start = row["start_time"]
                moment = start if isinstance(start, datetime) else dt_util.parse_datetime(str(start))
                if moment is None:
                    continue
                if moment.tzinfo is None:
                    moment = moment.replace(tzinfo=dt_util.get_default_time_zone())
                found[moment.astimezone(UTC)] = float(row["price"])
            except (KeyError, TypeError, ValueError):
                continue
        if found:
            out[str(home)] = found
    return out


class SupplierAhead:
    """Prices ahead for a supplier's sensor (Tibber's own, else EnergyZero), and the check."""

    def __init__(self, hass: HomeAssistant, entity: str, tariffs_for: Callable[[date], Any], platform: str | None = None) -> None:
        self.hass = hass
        self.entity = entity
        self.tariffs_for = tariffs_for
        self.platform = platform
        self.ez: dict[datetime, float] = {}
        """EnergyZero: start (UTC) → bare market price €/kWh (prices ahead, or only the check)."""
        self.own: dict[datetime, float] = {}
        """The supplier's own prices (Tibber): start (UTC) → all-in €/kWh."""
        self.ez_days: dict[date, int] = {}
        self.own_days: dict[date, int] = {}
        self.home: str | None = None
        self.homes = 0
        self.fetched_at: datetime | None = None
        self.last_error: str | None = None
        self._failed_at: datetime | None = None
        self.check: dict[str, dict[str, Any]] = {}
        """Local day → {n, sum_ct, max_ct, max_at}: sensor − (EnergyZero + table), in ct/kWh."""

    # ---------------------------------------------------------------- prices ahead
    @property
    def asks_supplier(self) -> bool:
        return self.platform == TIBBER and self.hass.services.has_service(TIBBER, "get_prices")

    def _wanted(self, now: datetime) -> list[date]:
        today = dt_util.as_local(now).date()
        days = [today]
        if dt_util.as_local(now).hour >= TOMORROW_FROM_HOUR:
            days.append(today + timedelta(days=1))
        return days

    def source_of(self, day: date) -> str | None:
        """Where the prices of ``day`` come from: ``tibber``, ``energyzero`` or None."""
        if self.own_days.get(day):
            return TIBBER
        if self.ez_days.get(day):
            return ENERGYZERO
        return None

    async def async_refresh(self, now: datetime | None = None) -> None:
        now = now or dt_util.utcnow()
        wanted = self._wanted(now)
        if self._failed_at is not None and now - self._failed_at < FAIL_PAUSE:
            return
        failed = False
        if self.asks_supplier and any(not self.own_days.get(d) for d in wanted):
            failed |= not await self._ask_tibber(now, wanted)
        for day in wanted:
            if self.ez_days.get(day):
                continue
            found = await self._fetch_energyzero(day)
            self.ez_days[day] = len(found)
            self.ez.update(found)
            # Without the supplier's own prices EnergyZero is the source: then a miss counts.
            failed |= not found and not self.own_days.get(day)
        self.fetched_at = now
        self._failed_at = now if failed else None
        keep = dt_util.as_local(now).date() - timedelta(days=1)
        self.ez = {k: v for k, v in self.ez.items() if dt_util.as_local(k).date() >= keep}
        self.own = {k: v for k, v in self.own.items() if dt_util.as_local(k).date() >= keep}
        self.ez_days = {d: n for d, n in self.ez_days.items() if d >= keep}
        self.own_days = {d: n for d, n in self.own_days.items() if d >= keep}

    async def _ask_tibber(self, now: datetime, wanted: list[date]) -> bool:
        tz = dt_util.get_default_time_zone()
        start = datetime.combine(wanted[0], datetime.min.time(), tz)
        end = datetime.combine(wanted[-1] + timedelta(days=1), datetime.min.time(), tz)
        try:
            response = await self.hass.services.async_call(
                TIBBER,
                "get_prices",
                {"start": start.strftime("%Y-%m-%d %H:%M:%S"), "end": end.strftime("%Y-%m-%d %H:%M:%S")},
                blocking=True,
                return_response=True,
            )
        except Exception as err:
            self.last_error = f"tibber: {type(err).__name__}: {err}"[:200]
            LOGGER.warning("Tibber prices ahead of %s not available: %s", self.entity, err)
            return False
        homes = tibber_homes(response)
        self.homes = len(homes)
        prices = self._pick_home(homes, now)
        if not prices:
            return False
        self.own.update(prices)
        for day in wanted:
            self.own_days[day] = sum(1 for k in prices if dt_util.as_local(k).date() == day)
        return any(self.own_days.get(d) for d in wanted)

    def _pick_home(self, homes: dict[str, dict[datetime, float]], now: datetime) -> dict[datetime, float]:
        """The home of the sensor: its price of now is the sensor's; one home is that home."""
        if not homes:
            return {}
        if len(homes) == 1:
            self.home = next(iter(homes))
            return next(iter(homes.values()))
        sensor = self._sensor_eur()
        if sensor is not None:
            for name, prices in homes.items():
                value = _at(prices, now)
                if value is not None and abs(value - sensor) <= MATCH_EUR:
                    self.home = name
                    return prices
        if self.home in homes:
            return homes[self.home]
        LOGGER.warning("Tibber has %s homes and none matches %s now; prices ahead from EnergyZero", len(homes), self.entity)
        return {}

    async def _fetch_energyzero(self, day: date) -> dict[datetime, float]:
        import aiohttp
        from homeassistant.helpers.aiohttp_client import async_get_clientsession

        from .core.backfill import ENERGYZERO_URL, energyzero_params, energyzero_prices

        tz = dt_util.get_default_time_zone()
        start = datetime.combine(day, datetime.min.time(), tz)
        stop = datetime.combine(day + timedelta(days=1), datetime.min.time(), tz) - timedelta(milliseconds=1)
        try:
            session = async_get_clientsession(self.hass)
            async with session.get(
                ENERGYZERO_URL, params=energyzero_params(start, stop), timeout=aiohttp.ClientTimeout(total=20)
            ) as response:
                response.raise_for_status()
                found = energyzero_prices(await response.json(content_type=None))
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            self.last_error = f"energyzero: {type(err).__name__}: {err}"[:200]
            LOGGER.warning("EnergyZero prices for %s (prices ahead of %s) not available: %s", day, self.entity, err)
            return {}
        return found

    def _sensor_eur(self) -> float | None:
        from .core.forecast_plan import unit_factor

        state = self.hass.states.get(self.entity)
        try:
            return float(state.state) * unit_factor(state.attributes) if state is not None else None
        except (TypeError, ValueError):
            return None

    def market(self) -> dict[datetime, tuple[float, int]]:
        """Start (UTC) → (bare market price €/kWh, minutes): per day the supplier's own prices
        (turned back with that day's tariffs) when there are, else EnergyZero."""
        from .prices import bare_from_all_in

        out: dict[datetime, tuple[float, int]] = {}
        cache: dict[date, Any] = {}
        own_steps = _steps(list(self.own))
        for start, value in self.own.items():
            day = dt_util.as_local(start).date()
            if day not in cache:
                cache[day] = self.tariffs_for(day)
            out[start] = (bare_from_all_in(value, cache[day]), own_steps[start])
        own_days = {dt_util.as_local(k).date() for k in self.own}
        ez_steps = _steps(list(self.ez))
        for start, value in self.ez.items():
            if dt_util.as_local(start).date() not in own_days:
                out[start] = (value, ez_steps[start])
        return out

    def raw(self, day: date, factor: float, market: dict[datetime, tuple[float, int]] | None = None) -> list[dict[str, Any]]:
        """``raw_today``-style items for a local day: bare market price in the sensor's unit."""
        market = self.market() if market is None else market
        out: list[dict[str, Any]] = []
        for start in sorted(market):
            local = dt_util.as_local(start)
            if local.date() == day:
                value, minutes = market[start]
                out.append({"start": local, "end": dt_util.as_local(start + timedelta(minutes=minutes)), "value": round(value / factor, 6)})
        return out

    def ahead(self, now: datetime) -> int:
        """Quarters ahead (the current one included) with a price."""
        here = _utc_quarter(now)
        total = 0
        for start, (_value, minutes) in self.market().items():
            end = start + timedelta(minutes=minutes)
            if end > here:
                total += max(1, int((end - max(start, here)).total_seconds() // 900))
        return total

    def ahead_source(self, now: datetime) -> str | None:
        return self.source_of(dt_util.as_local(now).date())

    # ---------------------------------------------------------------- check
    def observe(self, now: datetime, sensor_eur: float | None) -> None:
        """Set the sensor beside EnergyZero + tariff table for this quarter (a check, no correction)."""
        market = _at(self.ez, now)
        if sensor_eur is None or market is None:
            return
        local = dt_util.as_local(now)
        own = float(self.tariffs_for(local.date()).buy(market))
        diff = round((sensor_eur - own) * 100, 3)
        key = local.date().isoformat()
        day = self.check.setdefault(key, {"n": 0, "sum_ct": 0.0, "max_ct": 0.0, "max_at": None})
        day["n"] += 1
        day["sum_ct"] = round(day["sum_ct"] + diff, 3)
        if abs(diff) >= abs(day["max_ct"]):
            day["max_ct"] = diff
            day["max_at"] = local.strftime("%H:%M")
        for old in sorted(self.check)[:-CHECK_DAYS]:
            del self.check[old]

    def diagnostics(self, now: datetime | None = None) -> dict[str, Any]:
        now = now or dt_util.utcnow()
        days = sorted(set(self.ez_days) | set(self.own_days))
        return {
            "entity_kind": "supplier",
            "platform": self.platform,
            "ahead": self.ahead_source(now),
            "price_slots": self.ahead(now),
            "days": {
                d.isoformat(): {"source": self.source_of(d), "own": self.own_days.get(d, 0), "energyzero": self.ez_days.get(d, 0)}
                for d in days
            },
            "tibber_homes": self.homes or None,
            "fetched_at": self.fetched_at.isoformat() if self.fetched_at else None,
            "last_error": self.last_error,
            # Per day: mean and largest deviation sensor − (EnergyZero + table), ct/kWh.
            "supplier_check": {
                k: {
                    "n": v["n"],
                    "mean_ct": round(v["sum_ct"] / v["n"], 3) if v["n"] else None,
                    "max_ct": v["max_ct"],
                    "max_at": v["max_at"],
                }
                for k, v in sorted(self.check.items())
            },
        }

    # ---------------------------------------------------------------- schedule
    @callback
    def async_start(self) -> Callable[[], None]:
        async def refresh(now: datetime | None = None) -> None:
            try:
                await self.async_refresh(now)
            except Exception:  # prices ahead must never stop ZEPHYR
                LOGGER.exception("Prices ahead of %s failed", self.entity)

        @callback
        def check(now: datetime) -> None:
            self.observe(now, self._sensor_eur())

        self.hass.async_create_task(refresh(), eager_start=False)
        undo = [
            async_track_time_change(self.hass, refresh, minute=list(REFRESH_MINUTES), second=0),
            async_track_time_change(self.hass, check, minute=list(CHECK_MINUTES), second=0),
        ]

        def stop() -> None:
            for u in undo:
                u()

        return stop


def _at(prices: Mapping[datetime, float], moment: datetime) -> float | None:
    """The price of the slot ``moment`` is in (quarter, else hour)."""
    moment = moment.astimezone(UTC)
    for minutes in (15, 60):
        start = moment.replace(minute=moment.minute - moment.minute % minutes, second=0, microsecond=0)
        if start in prices:
            return prices[start]
    return None
