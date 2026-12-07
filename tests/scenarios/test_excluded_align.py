"""OPDRACHT-niet-uit-accu-sync-met-p1: a boiling-water tap kept out of the battery, its meter not in
step with the P1 (closed-loop simulator, the series of 7-12)."""

from __future__ import annotations

from sim.runner import Simulation
from zephyr_core.engine import ReasonCode

HOUSE = 722.0  # the battery delivered ±710 W, the P1 showed ±12 W
TAP = 2120.0


def _after(trace, start, end, values):  # type: ignore[no-untyped-def]
    return [v for t, v in zip(trace.t, values, strict=True) if start <= t < end]


def test_tap_on_the_meter_lags_no_dip() -> None:
    """On at t=100 in the P1; the meter shows 672, 720, then 111 for 8 s and 2 118 from t=110."""

    def meter(t: float) -> float:
        if t < 100:
            return 0.0
        if t < 101:
            return 672.0
        if t < 102:
            return 720.0
        return 111.0 if t < 110 else 2118.0

    sim = Simulation(load=lambda t: HOUSE + (TAP if t >= 100 else 0.0), excluded_load=meter)
    tr = sim.run(160)
    steady = _after(tr, 80, 100, tr.battery)
    level = sum(steady) / len(steady)
    assert abs(level + 710) < 30
    assert all(abs(b - level) <= 50 for b in _after(tr, 100, 160, tr.battery)), min(_after(tr, 100, 160, tr.battery))
    assert not [r for t, r in tr.results if t >= 100 and r.reason.code is ReasonCode.KEEP_AWAKE]


def test_tap_off_the_meter_leads_no_peak_into_the_grid() -> None:
    """Off at t=200 in the meter; the P1 still shows the tap (2 140 → 1 250 W) up to t=229."""

    def tap(t: float) -> float:
        if t < 20:
            return 0.0
        if t < 200:
            return TAP
        if t < 229:
            return TAP - (TAP - 530.0) * (t - 200) / 29  # the tail the P1 still sees
        return 0.0

    def meter(t: float) -> float:
        return 2118.0 if 20 <= t < 200 else 0.0

    sim = Simulation(load=lambda t: HOUSE + tap(t), excluded_load=meter)
    tr = sim.run(300)
    assert min(_after(tr, 190, 300, tr.battery)) >= -800  # never the whole house with the tap
    assert min(_after(tr, 229, 300, tr.grid)) > -100  # no peak into the grid when it really stops


def test_a_meter_in_step_with_the_p1_behaves_as_before() -> None:
    def meter(t: float) -> float:
        return 2118.0 if 50 <= t < 150 else 0.0

    sim = Simulation(load=lambda t: HOUSE + (2118.0 if 50 <= t < 150 else 0.0), excluded_load=meter)
    tr = sim.run(220)
    assert all(-760 <= b <= -660 for b in _after(tr, 40, 220, tr.battery))
