"""Expected energy bill (OPDRACHT-energierekening)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from zephyr_core.bill import bill
from zephyr_core.costs import Summary, Tariffs, summarize

T = Tariffs()


def _days(first: date, last: date, cost: float = 2.0, no_battery: float = 2.5) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    d = first
    while d <= last:
        out[d.isoformat()] = {
            "quarters": 96,
            "priced": 96,
            "cost": cost,
            "cost_no_battery": no_battery,
            "import_kwh": 8.0,
            "export_kwh": 1.0,
            "fixed": 1.0,
        }
        d += timedelta(days=1)
    return out


def _bill(days: dict[str, dict[str, float]], today: date, fixed: float, advance: float | None = None, share: float = 0.5) -> dict:
    month = summarize(days, today.replace(day=1), today, T)
    year = summarize(days, today.replace(month=1, day=1), today, T)
    return bill(days, today, share, month, year, fixed, advance)


def test_expectation_with_fixed_costs() -> None:
    today = date(2026, 12, 15)
    days = _days(date(2026, 11, 20), today - timedelta(days=1))
    days[today.isoformat()] = {**days[(today - timedelta(days=1)).isoformat()], "quarters": 48, "cost": 1.0, "cost_no_battery": 1.25}
    b = _bill(days, today, fixed=30.0, advance=160.0)
    assert (b["days_in_month"], b["days_passed"], b["days_left"]) == (31, 14, 17)
    assert b["cost_so_far"] == pytest.approx(14 * 2.0 + 1.0)
    assert b["mean_day_cost"] == pytest.approx(2.0) and b["mean_days"] == 7
    # Rest: 17 days with today, of which half has passed (and is in the cost so far).
    assert b["rest"] == pytest.approx(2.0 * 16.5)
    assert b["expected"] == pytest.approx(29.0 + 33.0 + 30.0)
    assert b["expected_no_battery"] == pytest.approx(14 * 2.5 + 1.25 + 2.5 * 16.5 + 30.0)
    assert b["advance_month"] == 160.0
    assert b["expected_no_solar"] is None and b["cost_no_solar_so_far"] is None


def test_no_expectation_without_fixed_costs() -> None:
    today = date(2026, 12, 15)
    b = _bill(_days(date(2026, 12, 1), today), today, fixed=0.0, advance=0.0)
    assert b["expected"] is None and b["fixed_month"] is None
    assert b["cost_so_far"] is not None and b["rest"] is not None
    assert b["advance_month"] is None
    assert b["year"]["total"] is None and b["year"]["cost"] is not None


def test_no_expectation_in_the_first_days() -> None:
    today = date(2026, 12, 3)
    b = _bill(_days(date(2026, 11, 1), today), today, fixed=30.0)
    assert b["days_passed"] == 2 and b["expected"] is None
    later = _bill(_days(date(2026, 11, 1), date(2026, 12, 4)), date(2026, 12, 4), fixed=30.0)
    assert later["expected"] is not None


def test_mean_over_fewer_days_at_the_start_of_the_data() -> None:
    today = date(2026, 12, 10)
    days = _days(date(2026, 12, 6), today)
    b = _bill(days, today, fixed=30.0)
    assert b["mean_days"] == 4


def test_year_from_the_first_day_with_data() -> None:
    today = date(2026, 12, 10)
    days = _days(date(2026, 11, 26), today)
    b = _bill(days, today, fixed=30.0)
    assert b["year"]["since"] == "2026-11-26"
    n = len(days)
    assert b["year"]["fixed"] == pytest.approx(n * 1.0)
    assert b["year"]["total"] == pytest.approx(b["year"]["cost"] + n * 1.0)
    assert isinstance(Summary(), Summary)
