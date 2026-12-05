"""From market prices to all-in prices for one supplier (NL, P2).

Pure Python.

Choices (documented for review):
- Import: buy = (market + markup + energy_tax) x (1 + vat), all excl. VAT
  before the VAT step. Markups stated incl. VAT are converted first.
- Export: ``sell`` follows the rule outside netting:
  (market + markup_export) x (1 + vat) + bonus if the supplier pays VAT on
  export (``export_vat``), else market + markup_export + bonus.
  ``markup_export`` is excl. VAT, the amount on top of the market price
  (negative = costs). A table value stated incl. VAT is converted only when
  ``export_vat`` is true; without VAT on export, incl. and excl. are equal.
- ``export_vat`` only applies to ``sell`` (outside netting). Within netting
  VAT is always included (see ``sell_in_saldo``).
- Bonus: ratio x base, only when the market price is positive. The base is
  the market price, or market + the export markup as received (incl. VAT
  when ``export_vat``). With ``solar_bonus_window``
  "daylight" the bonus only counts in quarters the consumer marks as
  daylight (the consumer decides, e.g. sun up). ``solar_bonus_max`` caps
  the bonus per kWh (EUR, no VAT). Yearly caps (kWh per year) are not
  modelled. There is no bonus on import.
- Within netting (NL until ``saldering_until``):
  sell_in_saldo = (market + markup_export_in_saldo + energy_tax) x (1 + vat)
  + bonus. ``markup_export_in_saldo`` defaults to the import markup (the
  supplier gives the markup back when netting); a supplier that keeps an
  amount within netting states it in the table.
- A missing export markup (``null`` and no user value) does not block the
  import price: ``sell`` (and ``sell_parts``) become None and the field is
  listed in ``SupplierRates.missing``, so the consumer can show a notice.
  A missing import markup still raises ValueMissing.
- The table holds default values. User amounts (asked by the consumer,
  e.g. ZEPHYR) always win and are all EUR/kWh **excl. VAT** (since 0.7.0):
  ``markup_import``, ``markup_export`` and ``markup_export_in_saldo``. The
  consumer may convert an amount incl. VAT with ``SupplierRates.vat_rate``.
"""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from .contract import (
    QUARTER,
    MarketPrice,
    PricePoint,
    SellParts,
    TariffValueMeta,
    nl_buy_parts,
    to_excl_vat,
)
from .tariff_table import ValueMissing, WrongCountry, active_period, resolve

HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class SupplierRates:
    """Resolved rates for one day."""

    vat_rate: float
    energy_tax: float  # excl. VAT
    markup_import: float  # excl. VAT
    markup_export: float | None  # as received; None = unknown
    markup_export_in_saldo: float  # excl. VAT, within netting
    solar_bonus: float  # ratio, 0 = none
    solar_bonus_max: float | None  # EUR/kWh cap on the bonus, None = no cap
    bonus_base: str  # "market" | "market_plus_markup"
    bonus_window: str | None  # None = always, "daylight"
    export_vat: bool
    saldering: bool
    resolution_minutes: int
    meta: tuple[TariffValueMeta, ...]
    missing: tuple[str, ...] = ()  # fields without a value; prices that need them are None


def _meta(tv: dict[str, Any]) -> TariffValueMeta:
    return TariffValueMeta(date.fromisoformat(tv["checked"]), bool(tv["verified"]))


def _dated(entries: list[dict[str, Any]] | None, on: date, what: str) -> dict[str, Any]:
    entry = active_period(entries or [], on)
    if entry is None or entry["tariff"].get("value") is None:
        raise ValueMissing(what)
    return entry["tariff"]


def country_rates(
    table: dict[str, Any], on: date, country: str = "NL"
) -> tuple[float, float, bool, tuple[TariffValueMeta, ...]]:
    """VAT rate, energy tax (excl. VAT), netting yes/no and their meta for a day."""
    c = table["countries"].get(country)
    if c is None:
        raise ValueMissing(f"{country}.vat")
    vat_tv = _dated(c.get("vat"), on, "vat")
    vat = float(vat_tv["value"])
    eb_tv = _dated(c.get("energy_tax"), on, "energy_tax")
    energy_tax = to_excl_vat(float(eb_tv["value"]), source_incl_vat=eb_tv["source_incl_vat"], vat_rate=vat)
    saldering_until = c.get("saldering_until")
    saldering = saldering_until is not None and on < date.fromisoformat(saldering_until)
    return vat, energy_tax, saldering, (_meta(vat_tv), _meta(eb_tv))


def resolve_rates(
    table: dict[str, Any],
    supplier: str,
    on: date,
    user: dict[str, float] | None = None,
    *,
    country: str = "NL",
    grid_area: str | None = None,
) -> Any:
    """Rates for ``supplier`` on ``on``; raises ValueMissing if unknown.

    Raises WrongCountry if the supplier belongs to another country than
    ``country`` (a BE supplier is never computed with the NL rules).
    NL returns ``SupplierRates``; BE (needs ``grid_area``) returns
    ``be.BeRates``. ``price_points`` and ``sell_in_saldo`` accept both.
    """
    user = user or {}
    s_country = table["suppliers"].get(supplier, {}).get("country")
    if s_country is not None and s_country != country:
        raise WrongCountry(supplier, s_country, country)
    if country == "BE":
        from .be import resolve_be_rates

        return resolve_be_rates(table, supplier, on, user, grid_area=grid_area)
    vat, energy_tax, saldering, country_meta = country_rates(table, on, country)
    meta: list[TariffValueMeta] = list(country_meta)

    s = table["suppliers"].get(supplier, {})
    period: dict[str, Any] = {}
    if s:
        period = active_period(s["contracts"]["dynamic"]["periods"], on) or {}

    def field(name: str) -> tuple[float, dict[str, Any] | None]:
        tv = period.get(name)
        value = resolve(name, tv, user.get(name))
        return value, (tv if user.get(name) is None else None)

    mi, mi_tv = field("markup_import")
    if mi_tv is not None:
        markup_import = to_excl_vat(mi, source_incl_vat=mi_tv["source_incl_vat"], vat_rate=vat)
        meta.append(_meta(mi_tv))
    else:
        markup_import = mi  # user value, excl. VAT
    export_vat = bool(period.get("export_vat", False))

    missing: list[str] = []
    me: float | None
    try:
        me, me_tv = field("markup_export")
    except ValueMissing:
        me, me_tv = None, None
        missing.append("markup_export")
    if me_tv is not None:
        meta.append(_meta(me_tv))
        if export_vat and me is not None:
            me = to_excl_vat(me, source_incl_vat=me_tv["source_incl_vat"], vat_rate=vat)

    ms_tv = period.get("markup_export_in_saldo")
    if user.get("markup_export_in_saldo") is not None:
        markup_export_in_saldo = float(user["markup_export_in_saldo"])  # excl. VAT
    elif ms_tv is not None and ms_tv.get("value") is not None:
        markup_export_in_saldo = to_excl_vat(
            float(ms_tv["value"]), source_incl_vat=ms_tv["source_incl_vat"], vat_rate=vat
        )
        meta.append(_meta(ms_tv))
    else:
        markup_export_in_saldo = markup_import

    bonus_tv = period.get("solar_bonus")
    solar_bonus = 0.0
    if bonus_tv is not None and bonus_tv.get("value") is not None:
        solar_bonus = float(bonus_tv["value"])
        meta.append(_meta(bonus_tv))
    max_tv = period.get("solar_bonus_max")
    solar_bonus_max: float | None = None
    if solar_bonus and max_tv is not None and max_tv.get("value") is not None:
        solar_bonus_max = float(max_tv["value"])
        meta.append(_meta(max_tv))

    return SupplierRates(
        vat_rate=vat,
        energy_tax=energy_tax,
        markup_import=markup_import,
        markup_export=me,
        markup_export_in_saldo=markup_export_in_saldo,
        solar_bonus=solar_bonus,
        solar_bonus_max=solar_bonus_max,
        bonus_base=period.get("solar_bonus_base", "market"),
        bonus_window=period.get("solar_bonus_window"),
        export_vat=export_vat,
        saldering=saldering,
        resolution_minutes=int(s.get("resolution_minutes", 15)) if s else 15,
        meta=tuple(meta),
        missing=tuple(missing),
    )


def to_hourly(prices: list[MarketPrice]) -> list[MarketPrice]:
    """Average quarter prices per hour (for suppliers that bill per hour)."""
    buckets: dict[datetime, list[MarketPrice]] = {}
    for p in prices:
        if p.end - p.start == HOUR:
            buckets.setdefault(p.start, []).append(p)
            continue
        hour = p.start.replace(minute=0, second=0, microsecond=0)
        buckets.setdefault(hour, []).append(p)
    out = []
    for hour in sorted(buckets):
        items = buckets[hour]
        out.append(MarketPrice(hour, hour + HOUR, sum(i.price for i in items) / len(items)))
    return out


def price_points(
    prices: list[MarketPrice],
    rates: Any,
    daylight: Callable[[datetime], bool] | None = None,
) -> list[PricePoint]:
    """All-in price per quarter.

    ``daylight(start)`` tells whether a quarter is daylight; it is needed
    when the supplier's bonus only counts in daylight.
    """
    from .be import BeRates, be_price_points

    if isinstance(rates, BeRates):
        return be_price_points(prices, rates)
    if rates.solar_bonus and rates.bonus_window == "daylight" and daylight is None:
        raise ValueError("daylight is needed for a bonus with window 'daylight'")
    source = to_hourly(prices) if rates.resolution_minutes == 60 else prices
    points: list[PricePoint] = []
    for mp in source:
        market = mp.price
        buy_parts = nl_buy_parts(
            market=market,
            markup=rates.markup_import,
            energy_tax=rates.energy_tax,
            vat_rate=rates.vat_rate,
        )
        me = rates.markup_export
        if me is None:
            export_vat = 0.0
        else:
            export_vat = (market + me) * rates.vat_rate if rates.export_vat else 0.0
        bonus: float | None = 0.0
        if rates.solar_bonus and market > 0:
            if rates.bonus_base == "market_plus_markup":
                received = None if me is None else me * (1 + rates.vat_rate) if rates.export_vat else me
                base = None if received is None else market + received
            else:
                base = market
            bonus = None if base is None else max(base, 0.0) * rates.solar_bonus
            if bonus is not None and rates.solar_bonus_max is not None:
                bonus = min(bonus, rates.solar_bonus_max)

        cursor = mp.start
        while cursor < mp.end:
            b = bonus
            if b and rates.bonus_window == "daylight" and not daylight(cursor):  # type: ignore[misc]
                b = 0.0
            sell_parts = (
                None
                if rates.markup_export is None or b is None
                else SellParts(markup=rates.markup_export, vat=export_vat, bonus=b)
            )
            points.append(PricePoint(cursor, cursor + QUARTER, market, buy_parts, sell_parts))
            cursor += QUARTER
    return points


def sell_in_saldo(point: PricePoint, rates: Any) -> float | None:
    """Value of exported energy within the netting balance (NL until 2027).

    (market + markup_export_in_saldo + energy_tax) x (1 + vat) + bonus;
    None after netting ends.
    """
    if not getattr(rates, "saldering", False):
        return None
    if point.sell_parts is not None:
        bonus = point.sell_parts.bonus
    elif rates.solar_bonus:
        return None  # bonus depends on the unknown export markup
    else:
        bonus = 0.0
    excl = point.market + rates.markup_export_in_saldo + rates.energy_tax
    return excl * (1 + rates.vat_rate) + bonus
