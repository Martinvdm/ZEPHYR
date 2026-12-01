"""Sensor contract (schema 1) for energieprijzen_nl_be.

Pure Python, no Home Assistant imports, so it can be tested on its own.

All amounts are in EUR/kWh. ``vat`` in the parts is an amount, not a rate.
Sign convention for ``sell``: positive means the customer receives money.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any, Iterable

SCHEMA_VERSION = 1

# Large attributes that must stay out of the recorder (16 KB limit per state).
UNRECORDED_ATTRIBUTES = frozenset({"prices", "raw_today", "raw_tomorrow", "check"})

# Rounding margin used when checking that parts add up to the total.
SUM_TOLERANCE = 1e-6

QUARTER = timedelta(minutes=15)


@dataclass(frozen=True)
class BuyParts:
    """Components of the all-in import price, EUR/kWh."""

    markup: float = 0.0
    energy_tax: float = 0.0
    network: float = 0.0
    levies: float = 0.0
    vat: float = 0.0

    def as_dict(self) -> dict[str, float]:
        return {
            "markup": self.markup,
            "energy_tax": self.energy_tax,
            "network": self.network,
            "levies": self.levies,
            "vat": self.vat,
        }


@dataclass(frozen=True)
class SellParts:
    """Components of the all-in export price, EUR/kWh.

    ``markup`` is negative when the supplier charges for export.
    ``energy_tax`` and ``vat`` hold the part that comes back within the
    netting balance (NL, until 2027); the consumer of the sensor decides
    whether to use them.
    """

    markup: float = 0.0
    energy_tax: float = 0.0
    vat: float = 0.0
    bonus: float = 0.0

    def as_dict(self) -> dict[str, float]:
        return {
            "markup": self.markup,
            "energy_tax": self.energy_tax,
            "vat": self.vat,
            "bonus": self.bonus,
        }


def compose_buy(market: float, parts: BuyParts) -> float:
    """buy = market + markup + energy_tax + network + levies + vat."""
    return market + parts.markup + parts.energy_tax + parts.network + parts.levies + parts.vat


def compose_sell(market: float, parts: SellParts) -> float:
    """sell = market + markup + energy_tax + vat + bonus (positive = received)."""
    return market + parts.markup + parts.energy_tax + parts.vat + parts.bonus


@dataclass(frozen=True)
class PricePoint:
    """One price interval (normally a quarter hour)."""

    start: datetime
    end: datetime
    market: float
    buy_parts: BuyParts = field(default_factory=BuyParts)
    # None = export price unknown (a table value is missing); buy is still valid.
    sell_parts: SellParts | None = field(default_factory=SellParts)

    def __post_init__(self) -> None:
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")
        if self.end <= self.start:
            raise ValueError("end must be after start")

    @property
    def buy(self) -> float:
        return compose_buy(self.market, self.buy_parts)

    @property
    def sell(self) -> float | None:
        if self.sell_parts is None:
            return None
        return compose_sell(self.market, self.sell_parts)

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "market": self.market,
            "buy": self.buy,
            "sell": self.sell,
            "buy_parts": self.buy_parts.as_dict(),
            "sell_parts": None if self.sell_parts is None else self.sell_parts.as_dict(),
        }


@dataclass(frozen=True)
class MarketPrice:
    """Market price for one interval, EUR/kWh excl. VAT (input)."""

    start: datetime
    end: datetime
    price: float


# --- NL formula ------------------------------------------------------------


def nl_buy_parts(
    *, market: float, markup: float, energy_tax: float, vat_rate: float
) -> BuyParts:
    """NL: buy = (market + markup + energy_tax) x (1 + vat).

    All inputs excl. VAT. Energy tax stays due at negative market prices,
    so ``buy`` can be negative or still positive.
    """
    vat = (market + markup + energy_tax) * vat_rate
    return BuyParts(markup=markup, energy_tax=energy_tax, vat=vat)


# --- VAT helpers -----------------------------------------------------------


def to_excl_vat(value: float, *, source_incl_vat: bool, vat_rate: float) -> float:
    """Normalise a tariff value to excl. VAT, based on how the source states it."""
    if source_incl_vat:
        return value / (1.0 + vat_rate)
    return value


# --- Tariff metadata -------------------------------------------------------


@dataclass(frozen=True)
class TariffValueMeta:
    """Provenance of one value taken from the tariff table."""

    checked: date
    verified: bool


def tariff_checked(values: Iterable[TariffValueMeta]) -> date | None:
    """Oldest ``checked`` of all values used."""
    dates = [v.checked for v in values]
    return min(dates) if dates else None


def tariff_verified(values: Iterable[TariffValueMeta]) -> bool:
    """True only if every value used is verified (and there is at least one)."""
    items = list(values)
    return bool(items) and all(v.verified for v in items)


# --- Time helpers ----------------------------------------------------------


def quarters_in_day(day: date, tz: tzinfo) -> int:
    """Number of quarter hours in a local day (92, 96 or 100 around DST)."""
    start = datetime(day.year, day.month, day.day, tzinfo=tz)
    nxt = day + timedelta(days=1)
    end = datetime(nxt.year, nxt.month, nxt.day, tzinfo=tz)
    seconds = end.timestamp() - start.timestamp()
    return int(seconds // QUARTER.total_seconds())


def expand_to_quarters(points: Iterable[PricePoint]) -> list[PricePoint]:
    """Split intervals longer than 15 minutes into equal quarters.

    An hourly price becomes four quarters with the same values.
    """
    out: list[PricePoint] = []
    for p in points:
        length = p.end - p.start
        if length == QUARTER:
            out.append(p)
            continue
        if length % QUARTER:
            raise ValueError(f"interval {length} is not a multiple of 15 minutes")
        cursor = p.start
        while cursor < p.end:
            out.append(
                PricePoint(
                    start=cursor,
                    end=cursor + QUARTER,
                    market=p.market,
                    buy_parts=p.buy_parts,
                    sell_parts=p.sell_parts,
                )
            )
            cursor += QUARTER
    return out


# --- Attribute builders ----------------------------------------------------


def _raw(points: list[PricePoint], key: str) -> list[dict[str, Any]]:
    return [
        {
            "start": p.start.isoformat(),
            "end": p.end.isoformat(),
            "value": getattr(p, key),
        }
        for p in points
    ]


def build_buy_attributes(
    *,
    supplier: str,
    country: str,
    today: list[PricePoint],
    tomorrow: list[PricePoint],
    market_source: str,
    tariff_values: list[TariffValueMeta],
    resolution_minutes: int = 15,
    region: str | None = None,
    grid_area: str | None = None,
    tomorrow_complete: bool = False,
    capacity_tariff: dict[str, Any] | None = None,
    check: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Attributes of the import (afname) sensor, schema 1."""
    checked = tariff_checked(tariff_values)
    return {
        "schema": SCHEMA_VERSION,
        "supplier": supplier,
        "country": country,
        "region": region,
        "grid_area": grid_area,
        "resolution_minutes": resolution_minutes,
        "currency": "EUR",
        "market_source": market_source,
        "tariff_checked": checked.isoformat() if checked else None,
        "tariff_verified": tariff_verified(tariff_values),
        "raw_today": _raw(today, "buy"),
        "raw_tomorrow": _raw(tomorrow, "buy"),
        "prices": [p.as_dict() for p in today + tomorrow],
        "tomorrow_complete": tomorrow_complete,
        "capacity_tariff": capacity_tariff,
        "check": check,
    }


def build_sell_attributes(
    *,
    supplier: str,
    today: list[PricePoint],
    tomorrow: list[PricePoint],
    tariff_values: list[TariffValueMeta],
) -> dict[str, Any]:
    """Attributes of the export (teruglevering) sensor, schema 1."""
    checked = tariff_checked(tariff_values)
    return {
        "schema": SCHEMA_VERSION,
        "supplier": supplier,
        "tariff_checked": checked.isoformat() if checked else None,
        "tariff_verified": tariff_verified(tariff_values),
        "raw_today": _raw(today, "sell"),
        "raw_tomorrow": _raw(tomorrow, "sell"),
    }
