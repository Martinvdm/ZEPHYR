"""Test vectors: fixed market days with the expected all-in prices.

Published next to the table. A consumer (ZEPHYR) runs ``check_vectors``
in its own tests, so its copy of the rules stays equal to this reference.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from . import __version__
from .contract import MarketPrice, quarters_in_day
from .fixed import FixedContract, fixed_price_points, fixed_rates, fixed_sell_in_saldo, nl_offpeak
from .pricing import price_points, resolve_rates, sell_in_saldo
from .tariff_table import ValueMissing

TZ = ZoneInfo("Europe/Amsterdam")
TOLERANCE = 1e-6
DECIMALS = 8

# Fixed amounts for suppliers whose table values are null (the consumer
# would ask the user for these).
# User values are excl. VAT (since 0.7.0).
USER_VALUES_FOR_NULL = {"markup_import": 0.02, "markup_export": -0.0218}

VECTOR_DAYS = (date(2026, 12, 1), date(2027, 1, 5))

# Fixed daylight rule for the vectors only (the consumer uses sun up/down):
# local time from 08:00 up to 17:00.
DAYLIGHT_LOCAL_HOURS = (8, 17)

# Extra vector: a custom supplier with a different markup within netting.
SALDO_CASE = {"markup_import": 0.02, "markup_export": -0.0218, "markup_export_in_saldo": -0.018}

# Fixed or variable contract (V18): the user's own amounts, excl. VAT.
BE_USER_VALUES = {"factor": 1.0, "markup_import": 0.02, "markup_export": -0.02, "fixed_per_day": 0.2}
# Belgian cases (P5b): supplier, user values, grid area.
BE_CASES = (
    ("eneco_be", {}, "fluvius_west"),
    ("eneco_be", {}, "fluvius_antwerpen"),
    ("engie_be", BE_USER_VALUES, "fluvius_west"),
)
FIXED_CASE = {"supply": 0.10, "supply_offpeak": 0.08, "feed_in": 0.05, "feed_in_cost": 0.02}


def vector_daylight(start: datetime) -> bool:
    h = start.astimezone(TZ).hour
    return DAYLIGHT_LOCAL_HOURS[0] <= h < DAYLIGHT_LOCAL_HOURS[1]


def market_day(day: date) -> list[MarketPrice]:
    """Deterministic quarter prices for a local day, including negatives."""
    start = datetime(day.year, day.month, day.day, tzinfo=TZ).astimezone(timezone.utc)
    n = quarters_in_day(day, TZ)
    out = []
    for i in range(n):
        # Evening peak, midday dip below zero.
        price = 0.11 + 0.0015 * ((i * 7) % 23) - (0.16 if 44 <= i < 56 else 0.0)
        s = start + timedelta(minutes=15 * i)
        out.append(MarketPrice(s, s + timedelta(minutes=15), round(price, 5)))
    return out


def _r(x: float | None) -> float | None:
    return None if x is None else round(x, DECIMALS)


def _compute(table, supplier, day, user, market, grid_area=None):
    if grid_area is not None:
        rates = resolve_rates(table, supplier, day, user, country="BE", grid_area=grid_area)
    else:
        rates = resolve_rates(table, supplier, day, user)
    pts = price_points(market, rates, vector_daylight)
    return [
        {
            "start": p.start.isoformat(),
            "daylight": vector_daylight(p.start),
            "market": _r(p.market),
            "buy": _r(p.buy),
            "sell": _r(p.sell),
            "sell_in_saldo": _r(sell_in_saldo(p, rates)),
            "buy_parts": {k: _r(v) for k, v in p.buy_parts.as_dict().items()},
            "sell_parts": None
            if p.sell_parts is None
            else {k: _r(v) for k, v in p.sell_parts.as_dict().items()},
        }
        for p in pts
    ]


def _compute_fixed(
    table: dict[str, Any], day: date, values: dict[str, float], grid: list[MarketPrice]
) -> list[dict[str, Any]]:
    rates = fixed_rates(table, day, FixedContract.from_dict(values))
    return [
        {
            "start": p.start.isoformat(),
            "offpeak": nl_offpeak(p.start),
            "buy": _r(p.buy),
            "sell": _r(p.sell),
            "sell_in_saldo": _r(fixed_sell_in_saldo(p, rates)),
        }
        for p in fixed_price_points(grid, rates, nl_offpeak)
    ]


def _grid(market: list[MarketPrice]) -> list[dict[str, str]]:
    return [{"start": m.start.isoformat(), "end": m.end.isoformat()} for m in market]


def build_vectors(table: dict[str, Any]) -> dict[str, Any]:
    """Vectors for every NL supplier in the table and a 'custom' supplier."""
    vectors = []
    suppliers = sorted(k for k, s in table["suppliers"].items() if s["country"] == "NL")
    cases: list[tuple[str, dict[str, float] | None]] = [(s, None) for s in suppliers + ["custom"]]
    cases.append(("custom", SALDO_CASE))
    for supplier, fixed in cases:
        for day in VECTOR_DAYS:
            market = market_day(day)
            user: dict[str, float] = dict(fixed or {})
            try:
                expected = _compute(table, supplier, day, user, market)
            except ValueMissing:
                user = dict(USER_VALUES_FOR_NULL)
                expected = _compute(table, supplier, day, user, market)
            vectors.append(
                {
                    "supplier": supplier,
                    "date": day.isoformat(),
                    "user_values": user,
                    "market": [
                        {"start": m.start.isoformat(), "end": m.end.isoformat(), "price": m.price}
                        for m in market
                    ],
                    "expected": expected,
                }
            )
    fixed_vectors = [
        {
            "date": day.isoformat(),
            "contract": dict(FIXED_CASE),
            "grid": _grid(market_day(day)),
            "expected": _compute_fixed(table, day, FIXED_CASE, market_day(day)),
        }
        for day in VECTOR_DAYS
    ]
    be_vectors = [
        {
            "supplier": supplier,
            "grid_area": area,
            "date": day.isoformat(),
            "user_values": dict(user),
            "market": [
                {"start": m.start.isoformat(), "end": m.end.isoformat(), "price": m.price} for m in market_day(day)
            ],
            "expected": _compute(table, supplier, day, dict(user), market_day(day), area),
        }
        for supplier, user, area in BE_CASES
        for day in VECTOR_DAYS
    ]
    return {
        "format": 1,
        "core_version": __version__,
        "tolerance": TOLERANCE,
        "daylight": {
            "rule": "local time from start hour up to end hour; consumers use their own daylight",
            "timezone": "Europe/Amsterdam",
            "local_hours": list(DAYLIGHT_LOCAL_HOURS),
        },
        "offpeak": {
            "rule": "Mon-Fri 23:00-07:00 and Sat-Sun all day, local time (nl_offpeak)",
            "timezone": "Europe/Amsterdam",
        },
        "units": "EUR/kWh",
        "vectors": vectors,
        "fixed_vectors": fixed_vectors,
        "be_vectors": be_vectors,
    }


def check_vectors(document: dict[str, Any], table: dict[str, Any]) -> list[str]:
    """Recompute every vector; return a list of mismatches (empty = all equal)."""
    errors: list[str] = []
    tol = float(document.get("tolerance", TOLERANCE))
    for v in document["vectors"]:
        market = [
            MarketPrice(datetime.fromisoformat(m["start"]), datetime.fromisoformat(m["end"]), m["price"])
            for m in v["market"]
        ]
        day = date.fromisoformat(v["date"])
        got = _compute(table, v["supplier"], day, v["user_values"], market)
        label = f"{v['supplier']} {v['date']}"
        if len(got) != len(v["expected"]):
            errors.append(f"{label}: {len(got)} quarters, expected {len(v['expected'])}")
            continue
        for g, e in zip(got, v["expected"]):
            for key in ("buy", "sell", "sell_in_saldo"):
                a, b = g[key], e[key]
                if (a is None) != (b is None) or (a is not None and abs(a - b) > tol):
                    errors.append(f"{label} {e['start']} {key}: {a} != {b}")
    for v in document.get("be_vectors", []):
        market = [
            MarketPrice(datetime.fromisoformat(m["start"]), datetime.fromisoformat(m["end"]), m["price"])
            for m in v["market"]
        ]
        got = _compute(table, v["supplier"], date.fromisoformat(v["date"]), v["user_values"], market, v["grid_area"])
        label = f"BE {v['supplier']} {v['grid_area']} {v['date']}"
        if len(got) != len(v["expected"]):
            errors.append(f"{label}: {len(got)} quarters, expected {len(v['expected'])}")
            continue
        for g, e in zip(got, v["expected"]):
            for key in ("buy", "sell"):
                a, b = g[key], e[key]
                if (a is None) != (b is None) or (a is not None and abs(a - b) > tol):
                    errors.append(f"{label} {e['start']} {key}: {a} != {b}")
    for v in document.get("fixed_vectors", []):
        grid = [
            MarketPrice(datetime.fromisoformat(g["start"]), datetime.fromisoformat(g["end"]), 0.0)
            for g in v["grid"]
        ]
        got = _compute_fixed(table, date.fromisoformat(v["date"]), v["contract"], grid)
        label = f"fixed {v['date']}"
        if len(got) != len(v["expected"]):
            errors.append(f"{label}: {len(got)} quarters, expected {len(v['expected'])}")
            continue
        for g, e in zip(got, v["expected"]):
            for key in ("buy", "sell", "sell_in_saldo"):
                a, b = g[key], e[key]
                if (a is None) != (b is None) or (a is not None and abs(a - b) > tol):
                    errors.append(f"{label} {e['start']} {key}: {a} != {b}")
    return errors
