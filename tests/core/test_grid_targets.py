"""Grid targets set by the user (OPDRACHT-doel-net-instelbaar §3, §5)."""

from __future__ import annotations

from sim.runner import Simulation, constant
from zephyr_core.controller import ControllerInput, ZeroMeterController
from zephyr_core.settings import Settings

PLUS25 = Settings(max_soc=95).with_changes(target_grid_deliver=25.0, target_grid_charge=25.0)


def _idle_at(settings: Settings, grid: float, interval: float = 1.0, no_export: bool = False) -> bool:
    """True when the controller leaves a set delivering 400 W alone at this grid power."""
    c = ZeroMeterController(settings)
    c.setpoint = -400
    out = c.step(ControllerInput(1000.0, grid, -400.0, 2400, 2400, interval, sample=1, no_export=no_export))
    return not out.regulated


def test_delivering_with_a_plus_25_target_settles_on_the_import_side() -> None:
    sim = Simulation(load=constant(400.0), solar=constant(0.0), settings=PLUS25)
    trace = sim.run(180)
    tail = trace.grid[-300:]
    assert all(g > 0 for g in tail), min(tail)
    assert abs(sum(tail) / len(tail) - 25) < 20


def test_dead_zone_lies_around_the_target() -> None:
    """+25 W with a dead zone of 25 W: 0…+50 W is left alone, −5 W is corrected."""
    assert _idle_at(PLUS25, 30.0) and _idle_at(PLUS25, 2.0) and _idle_at(PLUS25, 48.0)
    assert not _idle_at(PLUS25, -5.0)
    assert not _idle_at(PLUS25, 55.0)


def test_slow_meter_with_a_plus_25_target_never_goes_below_zero() -> None:
    """Slow meter (10 s): band 0…+75 W instead of letting up to 20 W go out."""
    assert _idle_at(PLUS25, 1.0, interval=10.0) and _idle_at(PLUS25, 74.0, interval=10.0)
    assert not _idle_at(PLUS25, -1.0, interval=10.0)
    assert not _idle_at(PLUS25, 76.0, interval=10.0)
    # Default target (+5 W): unchanged, up to 20 W may go out on a slow meter.
    default = Settings(max_soc=95)
    assert _idle_at(default, -15.0, interval=10.0) and not _idle_at(default, -25.0, interval=10.0)


def test_negative_export_price_keeps_a_negative_target_at_zero() -> None:
    minus = Settings(max_soc=95).with_changes(target_grid_deliver=-25.0)
    assert _idle_at(minus, -30.0)  # normally: −25 ± 25
    assert not _idle_at(minus, -30.0, no_export=True)  # negative price: aims at 0 W (± 25)
    assert _idle_at(minus, 10.0, no_export=True)


def test_charge_target_plus_25_takes_a_little_extra_with_sun() -> None:
    sim = Simulation(load=constant(400.0), solar=constant(1000.0), settings=PLUS25)
    trace = sim.run(180)
    assert abs(trace.battery[-1] - 625) < 40


def test_charge_target_plus_25_does_not_start_without_sun() -> None:
    sim = Simulation(load=constant(400.0), solar=constant(0.0), settings=PLUS25.with_changes(target_grid_deliver=5.0))
    sim.sets[0].soc = 95.0  # full: nothing to deliver, so only a charge start could happen
    trace = sim.run(180)
    assert max(trace.battery) <= 0


def test_crossed_targets_still_work() -> None:
    """Charge +25 / deliver −25 (the wrong way round): it still runs, without endless swapping."""
    crossed = Settings(max_soc=95).with_changes(target_grid_deliver=-25.0, target_grid_charge=25.0)

    def load(t: float) -> float:
        return 400.0 if int(t // 60) % 2 == 0 else 100.0

    sim = Simulation(load=load, solar=constant(300.0), settings=crossed)
    sim.run(1200)
    swaps = sum(1 for _, w in sim.sets[0].writes if "acMode" in w)
    assert swaps <= 25
