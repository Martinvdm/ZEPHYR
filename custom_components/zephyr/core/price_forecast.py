"""Price forecast from jeroen.nl as an optional source (OPDRACHT-prijsvoorspelling-jeroen).

ZEPHYR never fetches anything from jeroen.nl. It only reads the sensor of the HACS integration
ha-jeroen-nl, which the user installs with an API key of their own account. That sensor's
attribute ``prices`` lists the fixed quarters from now on and then the forecast quarters
(``forecast: true``, with ``market``, ``low`` and ``high``: the 80 % band, p10–p90).

* Only forecast quarters are used; the sensor's all-in ``price`` is not: ZEPHYR prices the bare
  ``market`` / ``low`` / ``high`` with its own tariffs, like every other slot.
* ha-jeroen-nl gives ``market`` bare but ``low`` and ``high`` **all-in** (its own tariff on top,
  seen 28-11: expected € 0.47, band € 0.66–0.82). Its all-in price is linear in the market price,
  so the line through the (``market``, ``price``) pairs of the attribute turns ``low`` and
  ``high`` back into bare prices (``_to_bare``). A band that still does not hold ``market``
  is dropped for that quarter (``market`` as ``low`` and ``high``), with a note.
* Units (€/kWh, €/MWh, cents) are recognised from the sensor, not assumed. Slots are kept by
  their start in UTC, so days of 92 or 100 quarters work.
* Nord Pool always leads: a forecast quarter is used only from the end of the last known price
  on, without a gap, never for the running quarter, and only while the forecast is fresh
  (≤ 36 h). Forecast slots are always *indicative*: not in the totals.

Pure Python.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, tzinfo
from typing import Any, Final

QUARTER: Final = timedelta(minutes=15)
STALE_AFTER: Final = timedelta(hours=36)

MODE_OFF: Final = "off"
MODE_INDICATIVE: Final = "indicative"
MODE_USE: Final = "use"
MODES: Final = (MODE_OFF, MODE_INDICATIVE, MODE_USE)
VALUE_LOW: Final = "low"
VALUE_MID: Final = "mid"
VALUES: Final = (VALUE_LOW, VALUE_MID)


@dataclass(frozen=True, slots=True)
class ForecastSlot:
    start: datetime
    end: datetime
    market: float
    low: float
    high: float
    band: bool
    """``low`` and ``high`` were given (else both equal ``market``)."""

    def value(self, which: str) -> float:
        return self.low if which == VALUE_LOW else self.market


@dataclass(slots=True)
class Forecast:
    slots: list[ForecastSlot] = field(default_factory=list)
    made: datetime | None = None
    issues: list[str] = field(default_factory=list)
    readable: bool = True
    """False when the sensor has a value but nothing could be read (a repair issue)."""
    band_all_in: int = 0
    """Forecast quarters whose band came all-in and was turned back into bare prices."""
    published: list[tuple[datetime, float]] = field(default_factory=list)
    """DynTarNL: (start, value) of its published (known) quarters, to tell the kind of its price."""


def _scale(unit: str) -> float:
    """Factor to €/kWh from the sensor's unit (attribute ``unit_of_measurement``)."""
    u = unit.replace(" ", "").lower()
    if "mwh" in u:
        return 0.001
    if u.startswith(("ct", "cent", "c/")):
        return 0.01
    return 1.0


def _time(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str):
        try:
            moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return moment.astimezone(UTC) if moment.tzinfo is not None else None


def _float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


BAND_MARGIN: Final = 0.002
"""€/kWh (in the sensor's unit, scaled): rounding room for ``low ≤ market ≤ high``."""


def _all_in_line(rows: Sequence[Any]) -> tuple[float, float] | None:
    """(slope, offset) of the sensor's all-in price against the market price, from all its rows.

    ``price = (market + markup + tax) × (1 + VAT)``: one line for the whole attribute. None
    without two different market prices (nothing to fit) or with a slope that is no tariff.
    """
    pairs = []
    for row in rows:
        if isinstance(row, Mapping):
            market, price = _float(row.get("market")), _float(row.get("price"))
            if market is not None and price is not None:
                pairs.append((market, price))
    if len(pairs) < 2:
        return None
    n = len(pairs)
    mx = sum(m for m, _ in pairs) / n
    my = sum(p for _, p in pairs) / n
    sxx = sum((m - mx) ** 2 for m, _ in pairs)
    if sxx <= 1e-12:
        return None
    slope = sum((m - mx) * (p - my) for m, p in pairs) / sxx
    if not 0.5 <= slope <= 2.0:
        return None
    return slope, my - slope * mx


def _brackets(low: float, value: float, high: float, margin: float) -> bool:
    return low - margin <= value <= high + margin


def parse_forecast(state_value: str | None, attributes: Mapping[str, Any]) -> Forecast:
    """The forecast quarters from the sensor's attributes."""
    out = Forecast(made=_time(attributes.get("forecast_made")))
    rows = attributes.get("prices")
    has_value = state_value not in (None, "", "unknown", "unavailable")
    if not isinstance(rows, list):
        out.readable = not has_value
        if has_value:
            out.issues.append("no_prices_attribute")
        return out
    factor = _scale(str(attributes.get("unit_of_measurement") or attributes.get("unit") or "€/kWh"))
    margin = BAND_MARGIN / factor
    line = _all_in_line(rows)
    without_band = all_in_bands = dropped = 0
    for row in rows:
        if not isinstance(row, Mapping) or row.get("forecast") is not True:
            continue
        start, end, market = _time(row.get("start")), _time(row.get("end")), _float(row.get("market"))
        if start is None or market is None:
            continue
        low, high = _float(row.get("low")), _float(row.get("high"))
        band = low is not None and high is not None
        if low is not None and high is not None:
            price = _float(row.get("price"))
            if not _brackets(low, market, high, margin) and price is not None and _brackets(low, price, high, margin) and line is not None:
                # All-in band around the all-in price: back to bare prices on the same line.
                slope, offset = line
                low, high = (low - offset) / slope, (high - offset) / slope
                all_in_bands += 1
            if not _brackets(low, market, high, margin):
                band, low, high = False, None, None
                dropped += 1
        else:
            without_band += 1
        out.slots.append(
            ForecastSlot(
                start=start,
                end=end or start + QUARTER,
                market=market * factor,
                low=min(low, market) * factor if low is not None else market * factor,
                high=max(high, market) * factor if high is not None else market * factor,
                band=band,
            )
        )
    out.slots.sort(key=lambda s: s.start)
    if without_band:
        out.issues.append(f"{without_band} forecast quarters without low/high: market used")
    if all_in_bands:
        out.band_all_in = all_in_bands
    if dropped:
        out.issues.append(f"{dropped} forecast quarters with a band that does not hold the market price: market used")
    if has_value and not rows:
        out.readable = False
        out.issues.append("empty_prices")
    return out


def stale(forecast: Forecast, now: datetime) -> bool:
    """Not refreshed for more than 36 h: by the run time, else by the first forecast quarter."""
    if forecast.made is not None:
        return now - forecast.made > STALE_AFTER
    if forecast.slots:
        return now - forecast.slots[0].start > STALE_AFTER
    return False


@dataclass(slots=True)
class Extension:
    markets: list[tuple[datetime, float, bool]]
    used: list[ForecastSlot]
    reason: str | None
    """Why nothing was used (``no_slots``, ``stale``, ``gap``, ``no_known_prices``), else None."""


def extend_markets(
    markets: Sequence[tuple[datetime, float, bool]],
    forecast: Forecast,
    now: datetime,
    tz: tzinfo,
    days: int,
    which: str = VALUE_LOW,
) -> Extension:
    """The horizon with forecast quarters after the last known (Nord Pool) price.

    ``markets``: (start, market, indicative) from ``horizon_markets``; its indicative quarters
    (today's pattern standing in for tomorrow) are replaced. The forecast runs from the end of the
    last known price for ``days`` days (to local midnight), without a gap; the running quarter
    always keeps its known price.
    """
    known = [m for m in markets if not m[2]]
    if not known:
        return Extension(list(markets), [], "no_known_prices")
    if days <= 0 or not forecast.slots:
        return Extension(list(markets), [], "no_slots")
    if stale(forecast, now):
        return Extension(list(markets), [], "stale")
    known_end = known[-1][0] + QUARTER
    local_end = known_end.astimezone(tz)
    # Up to the local midnight after the known prices end, plus (days − 1) days. Local wall-clock
    # arithmetic, so a day of 23 or 25 hours ends at midnight too.
    end = local_end.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=days)
    end_utc = end.astimezone(UTC)
    by_start = {s.start: s for s in forecast.slots}
    used: list[ForecastSlot] = []
    t = known_end
    while t < end_utc:
        slot = by_start.get(t)
        if slot is None:
            break  # a gap: nothing after it
        used.append(slot)
        t += QUARTER
    if not used:
        return Extension(list(markets), [], "gap")
    out = [m for m in markets if not m[2] and m[0] < known_end]
    out.extend((s.start, s.value(which), True) for s in used)
    return Extension(out, used, None)


def parse_dyntarnl(response: Mapping[str, Any] | None) -> Forecast:
    """The forecast quarters from the answer of DynTarNL's ``dyntarnl.get_prices`` (seen 4-12).

    The answer has ``records``; per quarter ``start``, ``end``, ``price_raw`` (the bare market
    price, €/kWh) and ``source`` (``published`` or ``forecast``). Forecast records also have
    ``spread_min``/``spread_max`` (the spread between the forecasters it averages; with one
    forecaster both equal the price) and ``fetched_at``. Only ``forecast`` records are used, with
    ``price_raw`` as the market price; a spread is the band only when it holds that price.
    """
    out = Forecast()
    if not isinstance(response, Mapping):
        out.readable = False
        out.issues.append("no_response")
        return out
    rows = response.get("records")
    if not isinstance(rows, list):
        out.readable = False
        out.issues.append("no_records")
        return out
    made: datetime | None = None
    dropped = 0
    for row in rows:
        if isinstance(row, Mapping) and row.get("source") == "published":
            start, value = _time(row.get("start")), _float(row.get("price_raw"))
            if start is not None and value is not None:
                out.published.append((start, value))
        if not isinstance(row, Mapping) or row.get("source") != "forecast":
            continue
        start, end, market = _time(row.get("start")), _time(row.get("end")), _float(row.get("price_raw"))
        if start is None or market is None:
            continue
        fetched = _time(row.get("fetched_at"))
        if fetched is not None and (made is None or fetched > made):
            made = fetched
        low, high = _float(row.get("spread_min")), _float(row.get("spread_max"))
        band = low is not None and high is not None and high - low > 1e-9
        if band and not _brackets(low, market, high, BAND_MARGIN):  # type: ignore[arg-type]
            band, dropped = False, dropped + 1
        out.slots.append(
            ForecastSlot(
                start=start,
                end=end or start + QUARTER,
                market=market,
                low=min(low, market) if band and low is not None else market,
                high=max(high, market) if band and high is not None else market,
                band=band,
            )
        )
    out.slots.sort(key=lambda s: s.start)
    out.made = made
    if dropped:
        out.issues.append(f"{dropped} forecast quarters with a spread that does not hold the price: price used")
    return out


def converted(forecast: Forecast, convert: Any) -> Forecast:
    """``forecast`` with ``convert(value)`` applied to market, low and high (OPDRACHT-prijsverwachting
    §2.1: back to the bare market price)."""
    out = Forecast(made=forecast.made, issues=list(forecast.issues), readable=forecast.readable, band_all_in=forecast.band_all_in)
    out.published = list(forecast.published)
    out.slots = [ForecastSlot(s.start, s.end, convert(s.market), convert(s.low), convert(s.high), s.band) for s in forecast.slots]
    return out


def scaled(forecast: Forecast, scale_for: Any) -> Forecast:
    """``forecast`` with its band widened around the market price by ``scale_for(slot)`` (§2.3)."""
    out = Forecast(made=forecast.made, issues=list(forecast.issues), readable=forecast.readable, band_all_in=forecast.band_all_in)
    out.published = list(forecast.published)
    for s in forecast.slots:
        f = scale_for(s)
        if not s.band or f is None or f == 1.0:
            out.slots.append(s)
            continue
        out.slots.append(
            ForecastSlot(s.start, s.end, s.market, s.market - f * (s.market - s.low), s.market + f * (s.high - s.market), True)
        )
    return out
