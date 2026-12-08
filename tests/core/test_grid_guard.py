"""Grid guard while charging from the grid (OPDRACHT-max-vermogen-en-netgrens B)."""

from __future__ import annotations

import pytest

from conftest import load_fixture
from zephyr_core.engine import Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.grid_guard import GridGuard, PhaseReading
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report


def _guard() -> GridGuard:
    return GridGuard(fuse_a=35, margin=90)  # 1 × 35 A: I_max 31.5 A ≈ 7.25 kW


def test_over_the_fuse_for_5_s_lowers_charging() -> None:
    g = _guard()
    house = PhaseReading(power=6500.0 + 2400.0)  # 8.9 kW at 230 V
    assert g.step(0, [house], 8900, 2400) is None
    assert g.step(4, [house], 8900, 2400) is None  # not yet 5 s
    cap = g.step(5, [house], 8900, 2400)
    # excess (38.7 − 31.5 A) × 230 V ≈ 1 655 W, plus 200 W: ≤ 0.75 kW − 200 W
    assert cap is not None and cap == pytest.approx(2400 - (8900 / 230 - 31.5) * 230 - 200)
    assert cap <= 550


def test_back_up_only_after_60_s_calm_in_steps_of_200_w() -> None:
    g = _guard()
    for t in range(0, 6):
        g.step(t, [PhaseReading(power=8900.0)], 8900, 2400)
    low = g.cap
    assert low is not None
    calm = PhaseReading(power=5000.0)  # 21.7 A, below 85 % of 31.5 A
    for t in range(6, 66):
        g.step(t, [calm], 5000, low)
    assert g.cap == low  # 60 s not yet over
    g.step(66, [calm], 5000, low)
    assert g.cap == low + 200
    g.step(70, [calm], 5000, low)
    assert g.cap == low + 200  # one step per 10 s
    g.step(76, [calm], 5000, low)
    assert g.cap == low + 400
    g.release(2400)
    assert g.cap is not None
    g.cap = 2400
    g.release(2400)
    assert g.cap is None


def test_measured_voltage_and_current_sensor() -> None:
    assert PhaseReading(power=7140.0, voltage=238.0).amps() == pytest.approx(30.0)
    assert PhaseReading(power=7140.0).amps() == pytest.approx(7140 / 230)
    assert PhaseReading(current=32.0, power=1.0).amps() == 32.0  # the current sensor wins


def test_three_phases_the_worst_phase_counts() -> None:
    g = GridGuard(fuse_a=25, margin=90)  # 22.5 A
    phases = [PhaseReading(current=10.0), PhaseReading(current=26.0, voltage=230.0), PhaseReading(current=5.0)]
    for t in range(0, 6):
        cap = g.step(t, phases, 9000, 2400)
    assert cap == pytest.approx(2400 - 3.5 * 230 - 200)


def test_grid_import_limit_in_watts() -> None:
    g = GridGuard(fuse_a=80, margin=100, max_import_w=6000)
    for t in range(0, 6):
        cap = g.step(t, [], 7000, 2400)
    assert cap == pytest.approx(2400 - 1000 - 200)


def _charging_view() -> SetView:
    data = load_fixture("charge_2400")
    data["properties"]["electricLevel"] = 50
    for pack in data["packData"]:
        pack["socLevel"] = 50
    return SetView("a", 1, parse_report(data), True)


def test_engine_lowers_fast_charging_on_a_full_house() -> None:
    e = ZephyrEngine(Settings(main_fuse=35, fuse_margin=90), Mode.FAST_CHARGE)
    e.day_of = lambda _now: "2026-12-01"  # type: ignore[method-assign]
    view = _charging_view()  # charging 2 400 W
    house = [PhaseReading(power=8900.0)]
    result = None
    for t in range(0, 8):
        e.p1_reported(float(t), 8900.0)
        result = e.step(float(t), [view], phases=house)
    assert result is not None and result.reason.code is ReasonCode.FAST_CHARGE
    assert result.setpoint <= 550
    assert result.reason.params["grid_limit"] == 31.5
    view_ = e.grid_guard.view()
    assert view_["interventions"] == {"2026-12-01": 1} and view_["peak_a"]["2026-12-01"] >= 38


def test_engine_no_limit_when_the_house_is_quiet() -> None:
    e = ZephyrEngine(Settings(main_fuse=35, fuse_margin=90), Mode.FAST_CHARGE)
    for t in range(0, 8):
        e.p1_reported(float(t), 3000.0)
        result = e.step(float(t), [_charging_view()], phases=[PhaseReading(power=3000.0)])
    assert result.setpoint == 2400


def test_group_fuse_limits_the_sets_together() -> None:
    e = ZephyrEngine(Settings(group_fuse=16, fuse_margin=90), Mode.FAST_CHARGE)
    e.enable_twin()
    views = []
    for k in ("1", "2", "3"):
        data = load_fixture("charge_2400")
        data["properties"]["electricLevel"] = 50
        data["properties"]["chargeMaxLimit"] = 1200
        for pack in data["packData"]:
            pack["socLevel"] = 50
        views.append(SetView(k, int(k), parse_report(data), True, capacity_kwh=2.4))
    result = None
    for t in range(0, 40, 2):
        result = e.step(float(t), views)
    assert result is not None and result.setpoint <= 16 * 230 * 0.9  # 3 312 W, not 3 600


def test_three_phases_without_readings_only_the_import_limit() -> None:
    g = GridGuard(fuse_a=25, margin=90)
    unknown = [PhaseReading(), PhaseReading(), PhaseReading()]
    for t in range(0, 8):
        assert g.step(t, unknown, 12000, 2400) is None  # 12 kW over 3 phases: not one phase of 52 A
    g = GridGuard(fuse_a=25, margin=90, max_import_w=10000)
    for t in range(0, 6):
        cap = g.step(t, unknown, 12000, 2400)
    assert cap == pytest.approx(2400 - 2000 - 200)


def _set(key: str, phase: str | None) -> SetView:
    data = load_fixture("charge_2400")
    data["properties"]["electricLevel"] = 50
    data["properties"]["chargeMaxLimit"] = 1200
    for pack in data["packData"]:
        pack["socLevel"] = 50
    return SetView(key, int(key), parse_report(data), True, capacity_kwh=2.4, phase=phase)


def _three(l1: float, l2: float, l3: float) -> list[PhaseReading]:
    return [PhaseReading(current=l1), PhaseReading(current=l2), PhaseReading(current=l3)]


def test_only_the_overloaded_phase_charges_less() -> None:
    """SPEC-meerdere-sets §7.3, sets on different phases: L1 over the limit → only the set on L1 goes down."""
    e = ZephyrEngine(Settings(main_fuse=25, fuse_margin=90), Mode.FAST_CHARGE)
    e.enable_twin()
    e.day_of = lambda _now: "2026-12-04"  # type: ignore[method-assign]
    views = [_set("1", "L1"), _set("2", "L2"), _set("3", "L3")]
    result = None
    for t in range(0, 40, 2):
        result = e.step(float(t), views, phases=_three(26.0, 10.0, 10.0))  # L1: 3.5 A over 22.5 A
    assert result is not None and result.reason.params.get("phases") == ["L1"]
    assert e.grid_guard.view()["phase_caps_w"].keys() == {"L1"}
    targets = result.targets
    assert targets["1"] < targets["2"] and targets["2"] >= 1100 and targets["3"] >= 1100
    assert targets["1"] <= 1200 - 3.5 * 230 - 200 + 10


def test_a_set_with_an_unknown_phase_counts_on_the_busiest_phase() -> None:
    e = ZephyrEngine(Settings(main_fuse=25, fuse_margin=90), Mode.FAST_CHARGE)
    e.enable_twin()
    views = [_set("1", "L1"), _set("2", None), _set("3", "L3")]
    result = None
    for t in range(0, 40, 2):
        result = e.step(float(t), views, phases=_three(10.0, 26.0, 10.0))  # L2 is over: only the unknown set is there
    assert result is not None
    assert result.targets["2"] < result.targets["1"] and result.targets["3"] >= 1100


def test_without_known_phases_the_total_is_guarded() -> None:
    e = ZephyrEngine(Settings(main_fuse=25, fuse_margin=90), Mode.FAST_CHARGE)
    e.enable_twin()
    views = [_set("1", None), _set("2", None)]
    for t in range(0, 40, 2):
        result = e.step(float(t), views, phases=_three(26.0, 10.0, 10.0))
    assert "phases" not in result.reason.params and e.grid_guard.view()["phase_caps_w"] == {}
    assert e.grid_guard.cap is not None


def _full_set(key: str, phase: str | None) -> SetView:
    data = load_fixture("charge_2400")
    data["properties"]["electricLevel"] = 50
    data["properties"]["chargeMaxLimit"] = 2400
    for pack in data["packData"]:
        pack["socLevel"] = 50
    return SetView(key, int(key), parse_report(data), True, capacity_kwh=2.4, phase=phase)


def test_the_default_circuit_is_per_phase_not_over_all_sets() -> None:
    """OPDRACHT-groepszekering-per-fase: two 2400 W sets on L1 and L3 charge 4,800 W, not 3,680."""
    e = ZephyrEngine(Settings(fuse_margin=100), Mode.FAST_CHARGE)
    e.enable_twin()
    views = [_full_set("1", "L1"), _full_set("2", "L3")]
    result = None
    for t in range(0, 60, 2):
        result = e.step(float(t), views)
    assert result is not None and result.setpoint > 16 * 230
    assert e.fuse_view() == []
    # On one phase they share 16 A, as before.
    e = ZephyrEngine(Settings(fuse_margin=100), Mode.FAST_CHARGE)
    e.enable_twin()
    views = [_full_set("1", "L3"), _full_set("2", "L3")]
    for t in range(0, 60, 2):
        result = e.step(float(t), views)
    assert result is not None and result.setpoint <= 16 * 230
    assert e.fuse_view() == [{"name": "phase:L3", "sets": [1, 2], "fuse_a": 16.0, "cap_w": 3680, "default": True}]


def test_headroom_per_phase_import_and_peak() -> None:
    """SPEC-zephyr-control Z4: W more from the grid now, after the house and the batteries."""
    from zephyr_core.grid_guard import headroom

    # One phase, 25 A × 90 % = 22.5 A, 2,300 W now: (22.5 − 10) × 230 = 2,875 W.
    total, per = headroom([PhaseReading(power=2300.0)], 2300.0, 22.5)
    assert total == 2875 and per == [2875]
    # Three phases: the busiest one counts, for a load spread over the three.
    phases = [PhaseReading(current=5.0), PhaseReading(current=15.0), PhaseReading(current=10.0)]
    total, per = headroom(phases, 6900.0, 22.5)
    assert per == [4025, 1725, 2875] and total == 3 * 1725
    # Within the maximum import and what the peak target leaves.
    assert headroom(phases, 6900.0, 22.5, max_import_w=9000)[0] == 2100
    assert headroom(phases, 6900.0, 22.5, max_import_w=9000, peak_room_w=500.0)[0] == 500
    # Over a limit: 0, not negative. Nothing known: None.
    assert headroom([PhaseReading(power=6000.0)], 6000.0, 22.5)[0] == 0
    assert headroom([PhaseReading()], None, 22.5) == (None, [None])
