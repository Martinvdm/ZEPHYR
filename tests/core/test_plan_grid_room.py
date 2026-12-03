"""Netgrens B.6: the planner charges from the grid only in the room the house leaves under the limit."""

from __future__ import annotations

import pytest

from zephyr_core.forecast_plan import grid_limits_for
from zephyr_core.planner import Action, Battery, PlannerSettings, Slot, plan, step

Q = 0.25


def _battery(limits: tuple = ()) -> Battery:  # type: ignore[type-arg]
    return Battery(capacity_kwh=10.0, charge_kw=2.4, deliver_kw=2.4, eta_in=1.0, eta_out=1.0, grid_limits=limits)


def test_one_phase_35a_house_6_5_kw_leaves_0_75_kw() -> None:
    limits = grid_limits_for(35, 90, three_phases=False, max_import_w=None)
    assert limits[0].kw == pytest.approx(7.245)
    slot = Slot(Q, buy=0.1, sell=0.05, load_kwh=6.5 * Q, solar_kwh=0.0)
    st = step(slot, _battery(limits), 0.0, Action.CHARGE)
    assert st.grid_charged == pytest.approx((7.245 - 6.5) * Q)
    assert (st.grid_import / Q) == pytest.approx(7.245)
    # Without a limit: the full 2.4 kW.
    assert step(slot, _battery(), 0.0, Action.CHARGE).grid_charged == pytest.approx(2.4 * Q)


def test_house_above_the_limit_no_grid_charging() -> None:
    limits = grid_limits_for(25, 90, three_phases=False, max_import_w=None)  # 5.175 kW
    slot = Slot(Q, buy=0.1, sell=0.05, load_kwh=6.0 * Q, solar_kwh=0.0)
    assert step(slot, _battery(limits), 0.0, Action.CHARGE).grid_charged == 0.0


def test_three_phases_a_third_of_the_house_on_the_sets_phase() -> None:
    limits = grid_limits_for(25, 90, three_phases=True, max_import_w=None)  # 5.175 kW per phase
    slot = Slot(Q, buy=0.1, sell=0.05, load_kwh=12.0 * Q, solar_kwh=0.0)
    st = step(slot, _battery(limits), 0.0, Action.CHARGE)
    assert st.grid_charged == pytest.approx((5.175 - 4.0) * Q)


def test_max_grid_import_and_the_excluded_load_count() -> None:
    limits = grid_limits_for(35, 90, three_phases=False, max_import_w=4000)
    slot = Slot(Q, buy=0.1, sell=0.05, load_kwh=1.0 * Q, solar_kwh=0.0, other_import_kwh=2.0 * Q)
    st = step(slot, _battery(limits), 0.0, Action.CHARGE)
    assert st.grid_charged == pytest.approx(1.0 * Q)  # 4 kW − 1 kW house − 2 kW airco


def test_solar_charging_is_not_limited() -> None:
    limits = grid_limits_for(25, 90, three_phases=False, max_import_w=None)
    slot = Slot(Q, buy=0.1, sell=0.05, load_kwh=6.0 * Q, solar_kwh=8.0 * Q)
    st = step(slot, _battery(limits), 0.0, Action.HOLD)
    assert st.charged == pytest.approx(2.0 * Q) and st.grid_charged == 0.0


def test_plan_moves_grid_charging_out_of_a_busy_quarter() -> None:
    """Two equally cheap quarters, the first with a 6.5 kW house on 1 × 35 A: the plan takes the
    full 2.4 kW in the second and only the room (0.745 kW) in the first, not what the guard would cut."""
    limits = grid_limits_for(35, 90, three_phases=False, max_import_w=None)
    cheap = [Slot(Q, 0.05, 0.0, 6.5 * Q, 0.0), Slot(Q, 0.05, 0.0, 0.3 * Q, 0.0)]
    dear = [Slot(Q, 0.60, 0.0, 0.5 * Q, 0.0) for _ in range(8)]
    battery = Battery(capacity_kwh=1.2, charge_kw=2.4, deliver_kw=2.4, eta_in=1.0, eta_out=1.0, grid_limits=limits)
    result = plan(cheap + dear, battery, 0.0, PlannerSettings(steps=24, charge_start_cost=0.0, hold_start_cost=0.0))
    grid = [s.grid_charged for s in result.steps[:2]]
    assert grid[0] == pytest.approx((7.245 - 6.5) * Q, abs=0.01)
    assert grid[1] == pytest.approx(2.4 * Q)


def test_airco_under_export_is_netted_at_the_sell_price() -> None:
    """Scan #18: under X the meter nets the air conditioner with the export."""
    from datetime import UTC, datetime

    from zephyr_core.forecast_plan import HorizonSlot, slot_cost, slot_export_kwh, slot_import_kwh

    hs = HorizonSlot(datetime(2026, 12, 3, 18, tzinfo=UTC), 0.3, 0.40, 0.10, 0.1, 0.0, False, excluded_kwh=0.2)
    st = step(Slot(Q, 0.40, 0.10, 0.1, 0.0), _battery(), 5.0, Action.EXPORT)
    assert st.grid_export == pytest.approx(0.5)
    assert slot_import_kwh(hs, st) == pytest.approx(0.0)
    assert slot_export_kwh(hs, st) == pytest.approx(0.3)
    assert slot_cost(hs, st) == pytest.approx(st.cost + 0.2 * 0.10)
