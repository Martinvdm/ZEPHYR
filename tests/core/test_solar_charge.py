"""Charging from solar: start on a lasting surplus, stop on a lasting import, minimum on-time.

OPDRACHT-zonneladen-airco-relais-apparaten §1: on a cloudy day 100-200 W of surplus started and
stopped the set 14-15 times a day (41 relay switches) for ~100 Wh.
"""

from __future__ import annotations

from collections.abc import Callable

from zephyr_core.controller import ControllerInput, ZeroMeterController
from zephyr_core.settings import Settings


class _House:
    """The grid sees the house minus solar plus what the battery charges (applied at once)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.controller = ZeroMeterController((settings or Settings()).validated())
        self.now = 0.0
        self.setpoints: list[tuple[float, int]] = []

    def run(self, seconds: int, surplus: Callable[[float], float] | float) -> list[int]:
        out = []
        for _ in range(seconds):
            extra = surplus(self.now) if callable(surplus) else surplus
            battery = float(self.controller.setpoint)
            grid = -extra + battery + (1 if int(self.now) % 2 else -1)  # a real meter moves a little
            result = self.controller.step(
                ControllerInput(
                    now=self.now,
                    grid_power=grid,
                    battery_power=battery,
                    max_charge=2400,
                    max_deliver=2400,
                    p1_interval=1.0,
                    sample=int(self.now),
                )
            )
            out.append(result.setpoint)
            self.setpoints.append((self.now, result.setpoint))
            self.now += 1.0
        return out


def _starts(setpoints: list[int]) -> int:
    return sum(1 for a, b in zip([0, *setpoints], setpoints, strict=False) if a <= 0 < b)


def test_a_small_surplus_does_not_start() -> None:
    house = _House()
    assert set(house.run(120, 150.0)) == {0}
    assert house.controller.solar_waiting is not None and 110 <= house.controller.solar_waiting <= 130  # 150 W − the 30 W charging target


def test_a_lasting_surplus_starts_after_the_window() -> None:
    house = _House()
    setpoints = house.run(40, 300.0)
    first = next(i for i, sp in enumerate(setpoints) if sp > 0)
    assert 28 <= first <= 34
    assert setpoints[-1] >= 250


def test_a_short_surplus_peak_does_not_start() -> None:
    # 10 s of 600 W in 30 s of 50 W: the mean stays below 250 W.
    house = _House()
    assert set(house.run(60, lambda t: 600.0 if 20 <= t < 30 else 50.0)) == {0}


def test_a_short_import_lowers_to_the_minimum_and_a_long_one_stops() -> None:
    house = _House(Settings(solar_min_on=0))
    house.run(40, 300.0)
    assert house.controller.setpoint > 0
    # The surplus falls away; charging at min_power gives ~40 W import (sun 60 W): not yet a stop.
    held = house.run(20, 60.0)
    assert all(sp == 100 for sp in held[5:])
    # A lasting import of ~80 W: stop after solar_stop_delay (30 s).
    after = house.run(60, 20.0)
    stop = next(i for i, sp in enumerate(after) if sp == 0)
    assert 25 <= stop <= 40


def test_minimum_on_time_keeps_charging_at_the_minimum() -> None:
    house = _House()
    house.run(40, 300.0)
    start = next(t for t, sp in house.setpoints if sp > 0)
    house.run(400, 0.0)  # the sun is gone: 100 W import while held at the minimum
    on = [t for t, sp in house.setpoints if sp > 0]
    assert on[-1] - start >= 299  # 5 min on
    assert house.controller.setpoint == 0  # and then off
    assert _starts([sp for _, sp in house.setpoints]) == 1


def test_minimum_on_time_does_not_hold_against_a_real_demand() -> None:
    # A kettle while charging: the house asks ~1 800 W, that is no dip to ride out.
    house = _House()
    house.run(40, 300.0)
    house.run(20, -1800.0)
    assert house.controller.setpoint <= 0


def test_a_cloudy_day_starts_rarely() -> None:
    # Clouds: 100-200 W of surplus with short dips to a small import, an hour long.
    import math

    house = _House()
    setpoints = house.run(3600, lambda t: 150 + 80 * math.sin(t / 40) - (150 if int(t) % 300 < 20 else 0))
    assert _starts(setpoints) <= 3
