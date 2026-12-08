"""Flexible loads (SPEC-zephyr-control Z2): an amount of energy before a deadline."""

from __future__ import annotations

import itertools
from datetime import UTC, datetime, timedelta

import pytest

from zephyr_core.flexible import FlexRequest, place_all, place_flexible, with_flexible
from zephyr_core.forecast_plan import QUARTER, HorizonSlot, excluded_import_kwh
from zephyr_core.planner import GridLimit

NOW = datetime(2026, 12, 8, 18, 0, tzinfo=UTC)


def _slots(prices: list[float], load_kw: float = 0.4, solar_kw: float = 0.0) -> list[HorizonSlot]:
    return [HorizonSlot(NOW + i * QUARTER, p, p, p * 0.5, load_kw / 4, solar_kw / 4, False) for i, p in enumerate(prices)]


def _req(kwh: float, hours: float = 12, **kw: object) -> FlexRequest:
    return FlexRequest("ev", kwh, NOW + timedelta(hours=hours), **{"max_w": 7400.0, "min_w": 1380.0, **kw})  # type: ignore[arg-type]


def test_the_cheapest_quarters_before_the_deadline() -> None:
    # Evening expensive, night cheap from quarter 24 (00:00) for 2 hours.
    prices = [0.40] * 24 + [0.10] * 8 + [0.30] * 16
    plan = place_flexible(_slots(prices), _req(7.4), (), NOW)
    assert plan.reachable and plan.kwh == pytest.approx(7.4)
    assert min(plan.quarters) >= NOW + 24 * QUARTER and max(plan.quarters) < NOW + 32 * QUARTER
    assert plan.cost == pytest.approx(0.74)
    blocks = plan.blocks()
    assert len(blocks) == 1 and blocks[0]["power_w"] == 7400


def test_the_deadline_and_not_reachable() -> None:
    prices = [0.20] * 48
    plan = place_flexible(_slots(prices), _req(30.0, hours=2), (), NOW)
    assert not plan.reachable and plan.kwh == pytest.approx(7.4 * 2)
    assert max(plan.quarters) < NOW + timedelta(hours=2)


def test_the_grid_limit_leaves_room_for_the_house() -> None:
    # 25 A on one phase (5.75 kW at 100 %), house 3 kW: 2.75 kW for the car, in 230 V steps of 6 A.
    limits = (GridLimit(5.75),)
    plan = place_flexible(_slots([0.2] * 16, load_kw=3.0), _req(2.0, min_w=1380, step_w=230), limits, NOW)
    assert all(kwh / 0.25 <= 2.75 + 1e-9 for kwh in plan.quarters.values())
    assert plan.blocks()[0]["power_w"] in (2760 - 230, 2530)
    # No room for the minimum: nothing.
    none = place_flexible(_slots([0.2] * 16, load_kw=5.0), _req(2.0), limits, NOW)
    assert none.kwh == 0 and not none.reachable


def test_solar_left_over_is_cheap_and_solar_only_uses_only_that() -> None:
    prices = [0.25] * 16
    slots = _slots(prices, load_kw=0.5, solar_kw=3.0)  # 2.5 kW left over
    plan = place_flexible(slots, _req(1.0, hours=4, source="solar_only", min_w=0), (), NOW)
    assert all(kwh / 0.25 <= 2.5 + 1e-9 for kwh in plan.quarters.values())
    assert plan.cost == pytest.approx(1.0 * 0.125)  # at the export price it does not earn


def test_not_interruptible_takes_one_window() -> None:
    prices = [0.1, 0.5, 0.1, 0.1, 0.1, 0.5, 0.1] + [0.3] * 9
    plan = place_flexible(_slots(prices), _req(3 * 1.85, hours=4, interruptible=False), (), NOW)
    starts = sorted(plan.quarters)
    assert starts == [NOW + i * QUARTER for i in (2, 3, 4)]


def test_min_block_keeps_runs_together() -> None:
    prices = [0.1, 0.5] * 8 + [0.2] * 16
    plan = place_flexible(_slots(prices), _req(3.7, hours=8, min_block_min=30), (), NOW)
    starts = sorted(plan.quarters)
    runs = 1 + sum(1 for a, b in itertools.pairwise(starts) if b - a != QUARTER)
    assert all(len(b) for b in plan.blocks()) and runs <= 1  # one run of ≥ 2 quarters, not single cheap quarters


def test_in_the_horizon_as_a_load_the_battery_does_not_feed() -> None:
    slots = _slots([0.1] * 8)
    plan = place_flexible(slots, _req(1.85, hours=2), (), NOW)
    out = with_flexible(slots, plan)
    first = min(plan.quarters)
    slot = next(s for s in out if s.start == first)
    assert slot.excluded_kwh == pytest.approx(plan.quarters[first]) and slot.load_kwh == pytest.approx(0.1)
    assert excluded_import_kwh(slot) == pytest.approx(plan.quarters[first])


def test_two_loads_share_the_grid_room() -> None:
    limits = (GridLimit(9.2),)  # 40 A one phase
    _out, plans = place_all(
        _slots([0.1] * 4 + [0.4] * 12, load_kw=0.0),
        [_req(7.4, hours=4), FlexRequest("boiler", 2.0, NOW + timedelta(hours=4), 2000.0)],
        limits,
        NOW,
    )
    for start in plans["ev"].quarters.keys() & plans["boiler"].quarters.keys():
        assert (plans["ev"].quarters[start] + plans["boiler"].quarters[start]) / 0.25 <= 9.2 + 1e-9
    assert plans["ev"].reachable and plans["boiler"].reachable


def test_a_run_that_has_started_goes_on() -> None:
    """§4.2.4: a new plan does not move a run that is going for a small gain."""
    prices = [0.20] * 8 + [0.19] * 8 + [0.30] * 16  # a little cheaper later
    first = place_flexible(_slots([0.20] * 8 + [0.25] * 24), _req(3.7, hours=8), (), NOW)
    assert min(first.quarters) == NOW
    later = NOW + QUARTER  # a quarter into the run, the prices moved a little
    slots = _slots(prices)
    fresh = place_flexible(slots, _req(3.7, hours=8), (), later)
    held = place_flexible(slots, _req(3.7, hours=8), (), later, previous=first)
    assert min(fresh.quarters) > later  # alone it would start again later
    assert later in held.quarters and held.reachable  # but the run goes on
    # A big gain moves it after all.
    cheap = _slots([0.20] * 8 + [0.01] * 8 + [0.30] * 16)
    moved = place_flexible(cheap, _req(3.7, hours=8), (), later, previous=first)
    assert later not in moved.quarters and moved.cost < held.cost


def test_a_run_that_may_not_pause_always_goes_on() -> None:
    first = place_flexible(_slots([0.2] * 32), _req(3.7, hours=8, interruptible=False), (), NOW)
    later = NOW + QUARTER
    cheap = _slots([0.2] * 8 + [0.01] * 24)
    held = place_flexible(cheap, _req(3.7, hours=8, interruptible=False), (), later, previous=first)
    assert later in held.quarters and sorted(held.quarters) == sorted(q for q in first.quarters if q >= later)
