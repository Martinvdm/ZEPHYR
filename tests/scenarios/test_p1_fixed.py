"""OPDRACHT-p1-stil-in-balans §2.6: a silent P1 at a fixed setpoint (plan L or X) is no reason for 0 W."""

from __future__ import annotations

from conftest import load_fixture
from zephyr_core.engine import Mode, ReasonCode, SetView, StepResult, ZephyrEngine
from zephyr_core.planner import Action as Plan
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report


def _view(power: int) -> SetView:
    """A set that does ``power`` (+ charging from the grid, − delivering)."""
    data = load_fixture("deliver_760")
    charge, deliver = max(power, 0), max(-power, 0)
    data["properties"].update(
        electricLevel=50,
        outputPackPower=charge,
        packInputPower=deliver,
        gridInputPower=charge,
        outputHomePower=deliver,
        inputLimit=charge,
        outputLimit=deliver,
    )
    return SetView("a", 1, parse_report(data), True, capacity_kwh=11.0)


def _run(
    e: ZephyrEngine, action: Plan, start: float, end: float, p1: dict[float, float], power: int, follow: bool = True
) -> tuple[list[tuple[float, StepResult]], int]:
    """Steps every 2 s; the P1 reports only at the times in ``p1``; the set does the last setpoint."""
    out = []
    t = start
    while t < end:
        if t in p1:
            e.p1_reported(t, p1[t])
        r = e.step(t, [_view(power)], plan_action=action, report_age=0.5)
        out.append((t, r))
        if follow:
            power = r.setpoint
        t += 2.0
    return out, power


def _meter(w: float) -> dict[float, float]:
    """A meter that reports every 2 s for 30 s, a watt up and down (so its interval is known)."""
    return {float(t): w + (t // 2) % 2 for t in range(0, 30, 2)}


def _engine() -> ZephyrEngine:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), Mode.FORECAST)
    e.set_live(True, 0.0, [_view(0)])
    return e


def test_charging_at_a_fixed_power_with_a_silent_meter_is_probed_and_held() -> None:
    """L 2 400 W, P1 2 504 W, then silent: no p1_stale, a probe of 30 W less; the meter answers, back to L."""
    e = _engine()
    out, power = _run(e, Plan.CHARGE, 0.0, 30.0, _meter(2504.0), 0)
    assert out[-1][1].reason.code is ReasonCode.PLAN_CHARGE
    full = out[-1][1].setpoint
    out, power = _run(e, Plan.CHARGE, 30.0, 46.0, {}, power)
    codes = [r.reason.code for _, r in out]
    assert ReasonCode.P1_STALE not in codes
    probe = next(r for _, r in out if r.reason.code is ReasonCode.P1_PROBE)
    assert probe.setpoint == full - 30 and probe.reason.params["fixed"] is True
    out, _ = _run(e, Plan.CHARGE, 46.0, 60.0, {46.0: 2474.0, 48.0: 2474.0, 50.0: 2474.0}, power)
    assert out[-1][1].reason.code is ReasonCode.PLAN_CHARGE and out[-1][1].setpoint == full
    assert e.p1_profile_view(60.0)["p1_probe_24h"]["alive"] == 1
    assert e.last_probe_fixed and e.p1_profile_view(60.0)["stale_24h"] == 0


def test_no_answer_holds_until_lost() -> None:
    e = _engine()
    out, power = _run(e, Plan.CHARGE, 0.0, 30.0, _meter(2504.0), 0)
    full = out[-1][1].setpoint
    out, _ = _run(e, Plan.CHARGE, 30.0, 100.0, {}, power)
    by_t = {t: r for t, r in out}
    assert ReasonCode.P1_STALE not in [r.reason.code for r in by_t.values()]
    held = [r for t, r in by_t.items() if r.reason.code is ReasonCode.P1_HOLD_FIXED]
    assert held and all(r.setpoint == full for r in held)
    assert by_t[98.0].reason.code is ReasonCode.P1_LOST  # 60 s after the last P1: the normal rule
    assert e.p1_profile_view(100.0)["p1_probe_24h"]["stale"] == 1


def test_close_to_the_grid_limit_is_the_normal_rule() -> None:
    """Last P1 within 500 W of the grid limit (35 A × 90 % × 230 V = 7 245 W): no holding."""
    e = _engine()
    _, power = _run(e, Plan.CHARGE, 0.0, 30.0, _meter(6900.0), 0)
    out, _ = _run(e, Plan.CHARGE, 30.0, 50.0, {}, power)
    codes = [r.reason.code for _, r in out]
    assert ReasonCode.P1_HOLD_FIXED not in codes and ReasonCode.P1_STALE in codes


def test_exporting_at_a_fixed_power_is_probed_with_less_export() -> None:
    e = _engine()
    out, power = _run(e, Plan.EXPORT, 0.0, 30.0, _meter(-2100.0), 0)
    assert out[-1][1].reason.code is ReasonCode.PLAN_EXPORT
    full = out[-1][1].setpoint
    out, power = _run(e, Plan.EXPORT, 30.0, 46.0, {}, power)
    probe = next(r for _, r in out if r.reason.code is ReasonCode.P1_PROBE)
    assert probe.setpoint == full + 30 and ReasonCode.P1_STALE not in [r.reason.code for _, r in out]
    out, _ = _run(e, Plan.EXPORT, 46.0, 56.0, {46.0: -2070.0, 48.0: -2070.0}, power)
    assert out[-1][1].reason.code is ReasonCode.PLAN_EXPORT and out[-1][1].setpoint == full


def test_a_set_that_does_not_follow_is_the_normal_rule() -> None:
    """The set does far less than its fixed setpoint: no holding (p1_stale as before)."""
    e = _engine()
    _run(e, Plan.CHARGE, 0.0, 30.0, _meter(2504.0), 0)
    out, _ = _run(e, Plan.CHARGE, 30.0, 50.0, {}, 800, follow=False)
    codes = [r.reason.code for _, r in out]
    assert ReasonCode.P1_HOLD_FIXED not in codes and ReasonCode.P1_STALE in codes
