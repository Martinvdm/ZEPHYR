"""M7c PR 2: failed starts live, learned start times, scan #12/#14/#15."""

from __future__ import annotations

from conftest import load_fixture
from sim.device import SimSet
from sim.runner import Simulation, constant
from zephyr_core.engine import Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.planner import Action as Plan
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report


def test_a_set_that_does_not_start_is_skipped_live() -> None:
    """A cold battery that never starts: failed start, blocked, another set takes over."""
    dead = SimSet(serial="EEB4AEXAMPLE009", capacity_kwh=3.84, soc=90.0, max_power=800.0, startup=1e9)
    good = [SimSet(serial=f"EEB4AEXAMPLE00{i}", capacity_kwh=3.84, soc=60.0 + i, max_power=800.0, startup=5.0) for i in range(2)]
    sim = Simulation(load=constant(400.0), solar=constant(0.0), sets=[dead, *good])
    sim.engine.set_live(True, 0.0, [])
    tr = sim.run(120)
    view = sim.engine.distributor.diagnostics(120.0)
    assert view["counts"]["failed_starts"] >= 1
    assert any(s.power < -100 for s in good)
    assert max(tr.grid[-20:]) < 100
    assert any(st["failed_starts"] for st in view["sets"].values())


def test_start_times_are_learned_per_set_cold() -> None:
    sets = [SimSet(serial=f"EEB4AEXAMPLE00{i}", capacity_kwh=3.84, soc=60.0 + i, max_power=800.0, startup=5.0) for i in range(2)]
    sim = Simulation(load=constant(1200.0), solar=constant(0.0), sets=sets)
    sim.engine.set_live(True, 0.0, [])
    sim.run(120)
    learned = [sim.engine.distributor.learned_start(key) for key in sim.engine.distributor.diagnostics(120.0)["sets"]]
    assert any(item["cold_s"] is not None and 3 <= item["cold_s"] <= 12 for item in learned)
    # §9: the live controller waits as long as the slowest set takes to start.
    assert sim.engine.controller.startup_time is not None and 3 <= sim.engine.controller.startup_time <= 12


def _view(key: str, number: int, **props: int) -> SetView:
    data = load_fixture("deliver_760")
    data["properties"].update(props)
    return SetView(key, number, parse_report(data), True, capacity_kwh=3.84)


def test_recharge_below_min_only_for_the_low_set() -> None:
    """Scan #14: set 2 below the minimum SOC gets the recharge power, set 1 nothing."""
    e = ZephyrEngine(Settings(min_soc=20, max_soc=100))
    low = _view("b", 2, electricLevel=12, outputHomePower=0, packInputPower=0)
    ok = _view("a", 1, electricLevel=60, outputHomePower=0, packInputPower=0)
    e.set_live(True, 0.0, [ok, low])
    result = None
    for t in range(0, 20, 2):
        e.p1_reported(float(t), 100.0)
        result = e.step(float(t), [ok, low])
    assert result is not None and result.reason.code is ReasonCode.RECHARGE_MIN
    assert result.targets["a"] == 0 and result.targets["b"] > 0


def test_charge_after_export_waits_the_restart_pause() -> None:
    """Scan #15: X then L at once is no direct reversal of all sets: L waits 120 s."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), Mode.FORECAST)
    view = _view("a", 1, electricLevel=60)
    e.set_live(True, 0.0, [view])
    for t in range(0, 30, 2):
        e.p1_reported(float(t), 300.0)
        r = e.step(float(t), [view], plan_action=Plan.EXPORT)
    assert r.reason.code is ReasonCode.PLAN_EXPORT
    e.p1_reported(30.0, 300.0)
    r = e.step(30.0, [view], plan_action=Plan.CHARGE)
    assert r.reason.code is ReasonCode.PLAN_CHARGE_WAIT
    for t in range(32, 160, 2):
        e.p1_reported(float(t), 300.0)
        r = e.step(float(t), [view], plan_action=Plan.CHARGE)
    assert r.reason.code is ReasonCode.PLAN_CHARGE


def test_a_set_that_refuses_to_charge_is_skipped() -> None:
    """A cold set accepts the charge command but does not charge: failed start, another set charges."""
    cold = SimSet(serial="EEB4AEXAMPLE009", capacity_kwh=3.84, soc=20.0, max_power=800.0, startup=5.0, refuses_charge=True)
    warm = [SimSet(serial=f"EEB4AEXAMPLE00{i}", capacity_kwh=3.84, soc=60.0 + i, max_power=800.0, startup=5.0) for i in range(2)]
    sim = Simulation(load=constant(200.0), solar=constant(1000.0), sets=[cold, *warm])
    sim.engine.set_live(True, 0.0, [])
    tr = sim.run(180)
    view = sim.engine.distributor.diagnostics(180.0)
    assert view["counts"]["failed_starts"] >= 1
    assert any(s.power > 300 for s in warm)
    assert min(tr.grid[-20:]) > -200  # the surplus is stored, not exported


def test_calibration_rest_blocks_delivering_at_once() -> None:
    """Scan #16: no 10 s of delivering at the start of the calibration rest."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100))
    view = _view("a", 1, electricLevel=60)
    e.set_live(True, 0.0, [view])
    e.p1_reported(0.0, 500.0)
    r = e.step(0.0, [view], discharge_blocked=True)
    assert r.setpoint >= 0
