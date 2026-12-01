"""The plan's grid import and cost include the excluded load (OPDRACHT-zonneladen-airco §2).

The air conditioner while heating runs from the grid whatever the battery does; the planner
leaves it out of its choice, but `grid_kw`, `expected_cost` and the day-ahead check must show it
(seen: plan_check import 2-3 kWh a day too low).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from zephyr_core.forecast_plan import QUARTER, BatteryInput, HorizonSlot, excluded_import_kwh, make_plan
from zephyr_core.plan_check import expectations
from zephyr_core.planner import Action, PlannerSettings

T0 = datetime(2026, 12, 2, 0, tzinfo=UTC)
BAT = BatteryInput(capacity_kwh=11.04, soc=50.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)


def _slot(i: int, buy: float, load: float = 0.2, solar: float = 0.0, excluded: float = 0.0) -> HorizonSlot:
    return HorizonSlot(T0 + i * QUARTER, buy - 0.15, buy, buy - 0.15, load, solar, False, excluded)


def test_excluded_import_is_what_the_solar_leaves() -> None:
    assert excluded_import_kwh(_slot(0, 0.3, load=0.2, excluded=0.1)) == pytest.approx(0.1)
    assert excluded_import_kwh(_slot(0, 0.3, load=0.2, solar=0.25, excluded=0.1)) == pytest.approx(0.05)
    assert excluded_import_kwh(_slot(0, 0.3, load=0.2, solar=0.5, excluded=0.1)) == 0.0


def test_grid_kw_includes_the_excluded_load() -> None:
    # One quarter, battery idle (H at a flat price, no later use): load 0.2 + excluded 0.1 → 1.2 kW.
    battery = BatteryInput(capacity_kwh=11.04, soc=10.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)
    outcome = make_plan([_slot(0, 0.30, excluded=0.1)], battery, T0, PlannerSettings())
    row = outcome.timeline()[0]
    assert row["battery_kw"] == 0
    assert row["grid_kw"] == pytest.approx(1.2)
    assert outcome.expected_cost == pytest.approx(0.3 * 0.30)


def test_a_delivering_quarter_still_imports_the_excluded_load() -> None:
    outcome = make_plan([_slot(0, 0.40, excluded=0.1)], BAT, T0, PlannerSettings())
    assert outcome.plan.actions[0] is Action.DELIVER
    row = outcome.timeline()[0]
    assert row["battery_kw"] == pytest.approx(-0.8)  # the battery covers the rest of the house
    assert row["grid_kw"] == pytest.approx(0.4)  # the air conditioner stays on the grid
    expected = expectations(outcome, T0.date(), UTC)[T0.isoformat()]
    assert expected["import"] == pytest.approx(0.1)
    assert expected["cost"] == pytest.approx(0.1 * 0.40)


def test_the_decisions_do_not_change_with_the_excluded_load() -> None:
    prices = [0.20] * 8 + [0.45] * 8 + [0.25] * 8 + [0.40] * 8
    without = make_plan([_slot(i, p) for i, p in enumerate(prices)], BAT, T0, PlannerSettings())
    with_ac = make_plan([_slot(i, p, excluded=0.15) for i, p in enumerate(prices)], BAT, T0, PlannerSettings())
    assert with_ac.plan.actions == without.plan.actions
    extra = sum(0.15 * p for p in prices)
    assert with_ac.expected_cost - without.expected_cost == pytest.approx(extra)
    assert len(prices) * QUARTER == timedelta(hours=8)
