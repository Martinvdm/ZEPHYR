"""Solar power now from inverters the sets do not see (screen Nu)."""

from __future__ import annotations

import pytest

from zephyr_core.solar_now import CounterPower, total, watts


def test_power_sensors_in_w_and_kw_are_added_up() -> None:
    assert watts("1500", "W") == 1500
    assert watts("1.2", "kW") == 1200
    assert watts("-3", "W") == 0  # an inverter at night
    assert watts("unavailable", "W") is None
    assert total([watts("1500", "W"), watts("1.2", "kW"), None]) == 2700
    assert total([None, None]) is None


def test_counter_estimate_from_steps_and_fading_out() -> None:
    c = CounterPower()
    assert c.power(0) is None
    c.observe(100.0, 0)  # reference only
    assert c.power(10) is None
    c.observe(100.1, 300)  # 0.1 kWh in 5 min = 1200 W
    assert c.power(300) == pytest.approx(1200)
    assert c.power(900) == pytest.approx(600)  # no new step: at most 0.1 kWh over 10 min
    c.observe(100.1001, 310)  # a step within 20 s is noise, no new measurement
    assert c.power(310) == pytest.approx(1200)


def test_a_drop_is_held_one_reading() -> None:
    """OPDRACHT-zonteller-dagreset: a single 0 between two readings is no step of energy (before:
    a power spike from 0 back to the old reading); still low after it, a reset."""
    from zephyr_core.solar_now import CounterPower

    c = CounterPower()
    c.observe(5.0, 0.0)
    c.observe(5.1, 360.0)  # 0.1 kWh in 6 min = 1000 W
    c.observe(0.0, 400.0)  # a glitch
    c.observe(5.15, 540.0)  # back: 0.05 kWh since 360 s = 1000 W, not 5.15 kWh at once
    assert c.power(540.0) == pytest.approx(1000.0)
    c.observe(0.0, 600.0)  # a reset (a counter of today)
    c.observe(0.0, 700.0)
    c.observe(0.02, 772.0)  # 0.02 kWh in 72 s = 1000 W
    assert c.power(772.0) == pytest.approx(1000.0)
