"""What the off-grid socket uses is not charging (OPDRACHT-offgrid-niet-als-laden §5)."""

from __future__ import annotations

import pytest

from conftest import load_fixture
from zephyr_core.models import SetStatus
from zephyr_core.totals import SetSnapshot, compute_totals
from zephyr_core.zensdk import derive_status, parse_report


def test_a_fridge_fed_from_the_grid_through_the_set_is_not_charging() -> None:
    r = parse_report(load_fixture("ac_plus_offgrid_passthrough"))
    assert r.ac_exchange == pytest.approx(80)  # the P1 sees it
    assert r.battery_power_ac == pytest.approx(0)
    assert derive_status(r, 10, 100) is not SetStatus.CHARGING
    assert r.charge_power_ac == 0  # the charged counter (outputPackPower) does not count it


def test_the_socket_fed_from_the_battery_is_delivering() -> None:
    r = parse_report(load_fixture("ac_plus_offgrid_delivering"))
    assert r.ac_exchange == pytest.approx(-500)
    assert r.battery_power_ac == pytest.approx(-580)
    assert derive_status(r, 10, 100) is SetStatus.DISCHARGING


def test_a_negative_offgrid_power_is_not_subtracted() -> None:
    r = parse_report(load_fixture("ac_plus_offgrid_feeding_in"))
    assert r.offgrid_power == 0  # read as 0: something feeds in, nothing is used
    assert r.battery_power_ac == pytest.approx(r.ac_exchange)
    assert r.ac_exchange == pytest.approx(300)


def test_totals_show_the_battery_not_the_socket() -> None:
    """The flow: house use = P1 − battery, so the fridge stays house use (80 W), not charging."""
    r = parse_report(load_fixture("ac_plus_offgrid_passthrough"))
    t = compute_totals([SetSnapshot(report=r, capacity_kwh=5.76, online=True)], 0.0)
    assert t.power == pytest.approx(0) and t.charge_power == pytest.approx(0)
    p1 = 80.0 + 300.0  # the house wiring uses 300 W, the set passes 80 W through
    assert p1 - t.power == pytest.approx(380)  # house use in the flow includes the fridge
