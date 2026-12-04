"""Smallest power per model and direction, and the restart margin (MEET-W9 §7)."""

from __future__ import annotations

from dataclasses import replace

from zephyr_core.controller import ControllerInput, ZeroMeterController
from zephyr_core.device_table import min_power_floor, min_power_of
from zephyr_core.settings import Settings


def test_2400_ac_plus_has_its_measured_standard_and_floor() -> None:
    assert min_power_of("SolarFlow 2400 AC+") == (50, 100, "model")
    assert min_power_floor("SolarFlow 2400 AC+") == (30, 50)


def test_unknown_model_keeps_100_w() -> None:
    deliver, charge, source = min_power_of("Something new")
    assert (deliver, charge, source) == (100, 100, "default")
    assert min(min_power_floor("Something new")) >= 20


def test_charging_uses_its_own_minimum() -> None:
    s = replace(Settings(), min_power=50, min_power_charge=100)
    assert s.min_for(-1) == 50
    assert s.min_for(1) == 100
    assert replace(s, min_power_charge=None).min_for(1) == 50


def _idle(margin: int) -> ZeroMeterController:
    s = replace(Settings(), min_power=100, min_power_restart_margin=margin).validated()
    controller = ZeroMeterController(s, trust_commands=False)
    controller.wait_for_reach = True
    controller.take_over(0, 0.0)
    return controller


def _run(controller: ZeroMeterController, grid: float, seconds: int) -> list[int]:
    out = []
    for i in range(seconds):
        now = 100.0 + i
        inp = ControllerInput(
            now=now, grid_power=grid, battery_power=0, max_charge=2400, max_deliver=2400, p1_interval=1.0, sample=int(now)
        )
        out.append(controller.step(inp).setpoint)
    return out


def test_no_restart_inside_the_margin() -> None:
    # 120 W import with a 100 W minimum: without margin it starts, with 50 W margin it waits.
    assert min(_run(_idle(0), grid=120, seconds=15)) < 0
    assert set(_run(_idle(50), grid=120, seconds=15)) == {0}


def test_restart_above_minimum_plus_margin() -> None:
    assert min(_run(_idle(50), grid=200, seconds=15)) < 0
