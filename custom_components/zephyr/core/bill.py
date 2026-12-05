"""Expected energy bill of the month and the real amount of the year (OPDRACHT-energierekening).

Month: the cost so far (energy incl. VAT, from the cost log), plus the rest of the month at the
mean cost per day of the last 7 full days, plus the fixed costs of the whole month. The
comparisons (without battery, without battery and solar) are worked out the same way. Year:
what was really paid from the first day with data this year, fixed costs from the log.

Without *Vast per maand* there is no expectation (the bill is not known without it); in the
first ``MIN_DAYS_PASSED`` days neither (too little to go on). Pure Python.
"""

from __future__ import annotations

import calendar
from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any, Final

from .costs import Summary

MEAN_DAYS: Final = 7
MIN_DAYS_PASSED: Final = 3
FULL_DAY_QUARTERS: Final = 92
"""Quarters of the shortest day (start of summer time): a day with fewer is not full."""


def _r(value: float | None) -> float | None:
    return None if value is None else round(value, 2)


def _day(totals: Mapping[str, Any]) -> Summary:
    return Summary(days=1, totals=dict(totals))


def _no_solar(summary: Summary) -> float | None:
    """Cost without battery and solar; None without solar (as ``includes_solar`` on Besparing)."""
    if summary.savings_solar is None:
        return None
    return float(summary.totals.get("cost_no_solar", 0.0))


def bill(
    days: Mapping[str, Mapping[str, Any]],
    today: date,
    today_share: float,
    month: Summary,
    year: Summary,
    fixed_month: float,
    advance_month: float | None,
    capacity: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """``days``: the cost log's day totals (ISO dates); ``today_share``: part of today passed (0–1);
    ``month`` / ``year``: the summaries of this month and year so far. ``capacity``: the Flemish
    capacity tariff (``peak.capacity_costs``), a line of its own on top of the fixed costs."""
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    days_passed = today.day - 1
    days_left = days_in_month - days_passed  # today counts as rest

    # Mean per day over the last full days before today (fewer at the start of the data).
    full: list[Summary] = []
    day = today - timedelta(days=1)
    first = min(days) if days else today.isoformat()
    while len(full) < MEAN_DAYS and day.isoformat() >= first:
        totals = days.get(day.isoformat())
        if totals is not None and totals.get("quarters", 0) >= FULL_DAY_QUARTERS:
            summary = _day(totals)
            if summary.cost is not None:
                full.append(summary)
        day -= timedelta(days=1)

    def mean(values: list[float | None]) -> float | None:
        known = [v for v in values if v is not None]
        return sum(known) / len(known) if full and len(known) == len(values) else None

    mean_cost = mean([s.cost for s in full])
    mean_no_battery = mean([s.cost_no_battery for s in full])
    mean_no_solar = mean([_no_solar(s) for s in full]) if _no_solar(month) is not None else None
    # Today is part of the rest; what it cost so far is already in the month.
    rest_days = max(days_left - min(max(today_share, 0.0), 1.0), 0.0)

    def rest(mean_value: float | None) -> float | None:
        return None if mean_value is None else mean_value * rest_days

    fixed = fixed_month if fixed_month else None
    so_far = month.cost
    so_far_no_battery = month.cost_no_battery
    so_far_no_solar = _no_solar(month)

    cap_month = float(capacity["eur"]) if capacity else 0.0
    cap_no_battery = float(capacity["eur_no_battery"]) if capacity else 0.0
    cap_year = float(capacity["year_eur"]) if capacity else 0.0

    def expected(cost: float | None, mean_value: float | None, cap: float = cap_month) -> float | None:
        if fixed is None or cost is None or mean_value is None or days_passed < MIN_DAYS_PASSED:
            return None
        return cost + mean_value * rest_days + fixed + cap

    year_cost = year.cost
    year_fixed = float(year.totals.get("fixed", 0.0))
    year_first = [k for k in days if k >= date(today.year, 1, 1).isoformat()]

    def year_total(cost: float | None) -> float | None:
        return None if fixed is None or cost is None else cost + year_fixed + cap_year

    return {
        "month": today.strftime("%Y-%m"),
        "days_in_month": days_in_month,
        "days_passed": days_passed,
        "days_left": days_left,
        "cost_so_far": _r(so_far),
        "cost_no_battery_so_far": _r(so_far_no_battery),
        "cost_no_solar_so_far": _r(so_far_no_solar),
        "mean_day_cost": _r(mean_cost),
        "mean_day_cost_no_battery": _r(mean_no_battery),
        "mean_day_cost_no_solar": _r(mean_no_solar),
        "mean_days": len(full),
        "rest": _r(rest(mean_cost)),
        "fixed_month": _r(fixed),
        "expected": _r(expected(so_far, mean_cost)),
        "expected_no_battery": _r(expected(so_far_no_battery, mean_no_battery, cap_no_battery)),
        "expected_no_solar": _r(expected(so_far_no_solar, mean_no_solar, cap_no_battery)),
        # The capacity tariff (Flanders): a line of its own; null elsewhere.
        "capacity_month": _r(cap_month) if capacity else None,
        "capacity_avg_kw": capacity["avg_kw"] if capacity else None,
        "advance_month": _r(advance_month) if advance_month else None,
        "import_kwh": _r(month.totals.get("import_kwh")),
        "export_kwh": _r(month.totals.get("export_kwh")),
        "year": {
            "since": min(year_first) if year_first else None,
            "cost": _r(year_cost),
            "fixed": _r(year_fixed),
            "capacity": _r(cap_year) if capacity else None,
            "total": _r(year_total(year_cost)),
            "total_no_battery": _r(year_total(year.cost_no_battery)),
            "total_no_solar": _r(year_total(_no_solar(year))),
        },
    }
