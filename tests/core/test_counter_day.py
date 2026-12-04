"""kWh today and power now from a counter (heat pump on *Stroom*)."""

from __future__ import annotations

import pytest

from custom_components.zephyr.core.counter_day import CounterDay


def test_today_power_and_a_new_day() -> None:
    c = CounterDay()
    c.observe("e", 100.0, 0.0, "d1")
    assert c.today("e", "d1") == 0.0 and not c.complete("e", "d1")  # started without an earlier value
    c.observe("e", 100.5, 600.0, "d1")
    assert c.today("e", "d1") == pytest.approx(0.5)
    assert c.power("e", 600.0) == pytest.approx(3000.0)
    c.observe("e", 101.0, 1200.0, "d2")
    assert c.today("e", "d2") == pytest.approx(0.5) and c.complete("e", "d2")
    assert c.today("e", "d3") == 0.0


def test_a_reset_counter_starts_again() -> None:
    c = CounterDay()
    c.observe("e", 50.0, 0.0, "d")
    c.observe("e", 51.0, 60.0, "d")
    c.observe("e", 0.2, 120.0, "d")
    c.observe("e", 0.5, 180.0, "d")
    assert c.today("e", "d") == pytest.approx(1.3)


def test_kept_over_a_restart() -> None:
    c = CounterDay()
    c.observe("e", 10.0, 0.0, "d")
    c.observe("e", 11.0, 60.0, "d")
    again = CounterDay()
    again.restore(c.as_dict())
    again.observe("e", 11.5, 7200.0, "d")
    assert again.today("e", "d") == pytest.approx(1.5)
    assert again.power("e", 7200.0) is None  # one reading since the restart
    assert again.today("x", "d") is None
