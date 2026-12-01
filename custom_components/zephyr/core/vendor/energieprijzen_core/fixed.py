"""Fixed and variable contracts as a catch-all (V18).

For a supplier without a dynamic contract in the table, the user enters
the amounts of their own contract; energy tax, VAT and netting come from
the table. Pure Python.

All user amounts are EUR/kWh **excl. VAT** (like ``user_values`` since 0.7.0):

- ``supply``: delivery rate (normal, or single rate), excl. VAT and excl.
  energy tax.
- ``supply_offpeak``: off-peak rate ("dal"), same basis; None = single rate.
- ``feed_in``: export compensation outside netting, as received (no VAT is
  added, like ``markup_export`` without ``export_vat``); None = unknown.
- ``feed_in_cost``: export costs per exported kWh, excl. VAT (positive =
  costs); VAT is added. Costs that are a fixed amount per month or per
  bracket are not per kWh: convert them yourself or leave them out.

Rules (same shape as the dynamic contract, with the market at 0):

- buy = (rate + energy_tax) x (1 + vat), rate = supply or supply_offpeak.
- sell (outside netting) = feed_in - feed_in_cost x (1 + vat).
- sell_in_saldo (within netting) = buy - feed_in_cost x (1 + vat): exported
  energy nets against import at the rate of that moment.
- ``PricePoint.market`` is 0.0: the contract does not follow the market.
  The rate sits in ``buy_parts.markup``; the sum rules still hold.
- Off-peak: ``offpeak(start)`` decides per quarter; ``nl_offpeak`` is a
  common rule (Mon-Fri 23:00-07:00 and the whole weekend, local time;
  public holidays not included). Required when ``supply_offpeak`` is set.
- A missing ``feed_in`` only blocks ``sell`` (``sell_parts`` None, field in
  ``missing``), like V17.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from .contract import QUARTER, MarketPrice, PricePoint, SellParts, TariffValueMeta, nl_buy_parts
from .pricing import country_rates

TZ_NL = ZoneInfo("Europe/Amsterdam")


@dataclass(frozen=True)
class FixedContract:
    """The user's own contract amounts, EUR/kWh excl. VAT."""

    supply: float
    supply_offpeak: float | None = None
    feed_in: float | None = None
    feed_in_cost: float = 0.0

    @classmethod
    def from_dict(cls, values: dict[str, Any]) -> "FixedContract":
        return cls(
            supply=float(values["supply"]),
            supply_offpeak=None if values.get("supply_offpeak") is None else float(values["supply_offpeak"]),
            feed_in=None if values.get("feed_in") is None else float(values["feed_in"]),
            feed_in_cost=float(values.get("feed_in_cost") or 0.0),
        )


@dataclass(frozen=True)
class FixedRates:
    """Resolved rates for one day of a fixed or variable contract."""

    vat_rate: float
    energy_tax: float  # excl. VAT
    saldering: bool
    contract: FixedContract
    meta: tuple[TariffValueMeta, ...]  # table values only (VAT, energy tax)
    missing: tuple[str, ...] = ()


def nl_offpeak(start: datetime) -> bool:
    """Common NL off-peak rule: Mon-Fri 23:00-07:00, Sat and Sun all day."""
    local = start.astimezone(TZ_NL)
    return local.weekday() >= 5 or local.hour >= 23 or local.hour < 7


def fixed_rates(
    table: dict[str, Any], on: date, contract: FixedContract, *, country: str = "NL"
) -> FixedRates:
    vat, energy_tax, saldering, meta = country_rates(table, on, country)
    missing = ("feed_in",) if contract.feed_in is None else ()
    return FixedRates(vat, energy_tax, saldering, contract, meta, missing)


def fixed_price_points(
    grid: Iterable[MarketPrice],
    rates: FixedRates,
    offpeak: Callable[[datetime], bool] | None = None,
) -> list[PricePoint]:
    """All-in price per quarter. ``grid`` only gives the times (prices are ignored)."""
    c = rates.contract
    if c.supply_offpeak is not None and offpeak is None:
        raise ValueError("offpeak is needed for a contract with an off-peak rate")
    sell_parts: SellParts | None = None
    if c.feed_in is not None:
        sell_parts = SellParts(markup=c.feed_in - c.feed_in_cost, vat=-c.feed_in_cost * rates.vat_rate)
    points: list[PricePoint] = []
    for mp in grid:
        cursor = mp.start
        while cursor < mp.end:
            rate = c.supply_offpeak if c.supply_offpeak is not None and offpeak(cursor) else c.supply  # type: ignore[misc]
            buy_parts = nl_buy_parts(market=0.0, markup=rate, energy_tax=rates.energy_tax, vat_rate=rates.vat_rate)
            points.append(PricePoint(cursor, cursor + QUARTER, 0.0, buy_parts, sell_parts))
            cursor += QUARTER
    return points


def fixed_sell_in_saldo(point: PricePoint, rates: FixedRates) -> float | None:
    """Value of exported energy within netting; None after netting ends."""
    if not rates.saldering:
        return None
    return point.buy - rates.contract.feed_in_cost * (1 + rates.vat_rate)
