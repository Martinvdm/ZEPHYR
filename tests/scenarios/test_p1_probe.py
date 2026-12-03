"""OPDRACHT-p1-stil-in-balans: a silent meter in balance gets a probe, not 0 W at once."""

from __future__ import annotations

from sim.runner import Simulation, constant
from zephyr_core.engine import ReasonCode


def _codes(sim: Simulation, tr, t0: float, t1: float) -> list[ReasonCode]:  # type: ignore[no-untyped-def]
    return [r.reason.code for t, r in tr.results if t0 <= t < t1]


def test_silent_meter_in_balance_is_probed_and_answers() -> None:
    """Delivering ±290 W, the meter reads exactly 0 and stays silent: probe, the meter answers, no 0 W."""
    sim = Simulation(load=constant(290.0), solar=constant(0.0), p1_change_only_band=12.0, step_interval=1.0)
    tr = sim.run(600)
    codes = [r.reason.code for _, r in tr.results]
    assert ReasonCode.P1_PROBE in codes
    assert ReasonCode.P1_STALE not in codes
    view = sim.engine.p1_profile_view(600.0)
    assert view["p1_probe_24h"]["alive"] >= 1 and view["p1_probe_24h"]["stale"] == 0
    assert view["stale_24h"] == 0
    # The set never stopped: no 0 W while the house asks 290 W after the start.
    assert min(-b for b in tr.battery[len(tr.battery) // 4 :]) > 150


def test_meter_that_does_not_answer_goes_to_zero() -> None:
    """The meter is really gone: after the probe and its timeout, p1_stale (0 W)."""
    sim = Simulation(load=constant(290.0), solar=constant(0.0), p1_outages=[(200.0, 1000.0)], step_interval=1.0)
    tr = sim.run(300)
    codes = _codes(sim, tr, 200.0, 300.0)
    assert ReasonCode.P1_PROBE not in codes or ReasonCode.P1_STALE in codes
    assert ReasonCode.P1_STALE in codes


def test_silence_outside_the_dead_zone_is_no_probe() -> None:
    """The last value was +400 W: not balanced; no probe."""
    sim = Simulation(load=constant(3400.0), solar=constant(0.0), p1_outages=[(200.0, 260.0)], step_interval=1.0)
    tr = sim.run(260)
    assert ReasonCode.P1_PROBE not in _codes(sim, tr, 200.0, 260.0)


def test_old_report_of_the_sets_is_no_probe() -> None:
    """The sets' side is not fresh either: no probe, p1_stale as before."""
    sim = Simulation(load=constant(290.0), solar=constant(0.0), p1_change_only_band=12.0, step_interval=1.0, poll_interval=1000.0)
    tr = sim.run(600)
    codes = [r.reason.code for _, r in tr.results]
    assert ReasonCode.P1_PROBE not in codes and ReasonCode.P1_STALE in codes


def test_charging_in_balance_is_probed_with_less_charging() -> None:
    sim = Simulation(load=constant(0.0), solar=constant(600.0), p1_change_only_band=35.0, step_interval=1.0)
    tr = sim.run(900)
    probes = [r for _, r in tr.results if r.reason.code is ReasonCode.P1_PROBE]
    assert probes and all(r.setpoint > 0 for r in probes)
    assert ReasonCode.P1_STALE not in [r.reason.code for _, r in tr.results]


def test_empty_battery_with_a_silent_meter_is_no_probe() -> None:
    """§2.5: setpoint 0 (the battery is empty), the meter silent at 0: nothing to probe with."""
    from sim.device import SimSet

    sim = Simulation(load=constant(5.0), solar=constant(0.0), sets=[SimSet(soc=10.0)], p1_change_only_band=12.0, step_interval=1.0)
    tr = sim.run(300)
    assert ReasonCode.P1_PROBE not in [r.reason.code for _, r in tr.results]
    assert sim.engine.p1_profile_view(300.0)["p1_probe_24h"] == {"alive": 0, "stale": 0}


def test_meter_back_after_missing_at_the_start_is_no_probe() -> None:
    """§2.5: P1 missing for the first seconds, then back: no probe, the counter stays 0."""
    sim = Simulation(load=constant(290.0), solar=constant(0.0), p1_outages=[(0.0, 3.0)], step_interval=1.0)
    tr = sim.run(120)
    assert ReasonCode.P1_PROBE not in [r.reason.code for _, r in tr.results]
    assert sim.engine.probe_seq == 0


def test_restored_probes_count_but_are_not_new() -> None:
    """§2.5: probes restored after a restart count in p1_probe_24h, but the log sees no new probe;
    a probe running at a reload is dropped without a result."""
    sim = Simulation(load=constant(290.0), solar=constant(0.0), p1_change_only_band=12.0, step_interval=1.0)
    sim.run(600)
    stored = sim.engine.probes_export(600.0, 10_000.0)
    assert stored
    fresh = Simulation(load=constant(290.0), solar=constant(0.0)).engine
    fresh.probes_restore(stored, 50.0, 10_050.0)
    assert fresh.probe_seq == 0
    assert fresh.p1_profile_view(50.0)["p1_probe_24h"]["alive"] == len(stored)
    fresh._probe = {"at": 49.0, "p1_at": 1.0, "setpoint": -260, "result": None}
    fresh.abort_probe()
    assert fresh._probe is None and fresh.p1_profile_view(50.0)["p1_probe_24h"]["alive"] == len(stored)
