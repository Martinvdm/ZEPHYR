"""OPDRACHT-herstart-standby §1–§2: going live takes the set's reported state over."""

from __future__ import annotations

from conftest import load_fixture
from zephyr_core.engine import Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.planner import Action as Plan
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report

STANDBY = {"smartMode": 0, "inputLimit": 0, "outputLimit": 0, "packInputPower": 0, "outputHomePower": 0, "gridInputPower": 0}
IDLE = {**STANDBY, "smartMode": 1}


def _view(fixture: str = "standby", **props: int) -> SetView:
    data = load_fixture(fixture)
    data["properties"].update(props)
    return SetView("a", 1, parse_report(data), True)


def _engine() -> ZephyrEngine:
    return ZephyrEngine(Settings(min_soc=10, max_soc=100), Mode.FORECAST)


def _run(e: ZephyrEngine, view: SetView, plan: Plan, grid: float, start: float, seconds: float, every: float = 2.0) -> list:  # type: ignore[type-arg]
    out = []
    t = start
    while t < start + seconds:
        e.p1_reported(t, grid)
        out.append(e.step(t, [view], plan_action=plan))
        t += every
    return out


def _sent(results: list) -> list[str]:  # type: ignore[type-arg]
    return [c.kind for r in results for c in r.commands]


def test_standby_with_hold_sends_nothing_and_no_flash_after_5_minutes() -> None:
    e = _engine()
    view = _view(**STANDBY)
    e.set_live(True, 0.0, [view])
    results = _run(e, view, Plan.HOLD, 200.0, 0.0, 400.0)
    assert _sent(results) == []
    assert e.adopted == {"a": "standby"} and e.first_commands == {}


def test_idle_in_smart_mode_goes_to_standby_after_5_minutes_as_now() -> None:
    e = _engine()
    view = _view(**IDLE)
    e.set_live(True, 0.0, [view])
    first = _run(e, view, Plan.HOLD, 200.0, 0.0, 60.0)
    assert _sent(first) == []  # nothing now
    later = _run(e, view, Plan.HOLD, 200.0, 60.0, 300.0)
    assert _sent(later) == ["standby"]
    assert e.adopted == {"a": "idle"}


def test_standby_with_deliver_starts_normally() -> None:
    e = _engine()
    view = _view(**STANDBY)
    e.set_live(True, 0.0, [view])
    results = _run(e, view, Plan.DELIVER, 500.0, 0.0, 20.0)
    assert "power" in _sent(results)
    assert len(e._sets["a"].counters.relay_commanded) == 1
    assert e.first_commands == {"a": "power"}


def test_no_report_yet_waits_for_the_first_report() -> None:
    e = _engine()
    e.set_live(True, 0.0, [])
    view = _view(**STANDBY)
    results = _run(e, view, Plan.HOLD, 200.0, 0.0, 400.0)
    assert _sent(results) == [] and e.adopted == {"a": "standby"}


CHARGING = {"inputLimit": 2400, "outputLimit": 0, "gridInputPower": 2400, "smartMode": 1}


def test_restart_while_charging_from_the_grid_goes_to_zero_without_solar_charging() -> None:
    """§2: the set charges 2.4 kW from the grid, the meter imports 500 W, the plan holds."""
    e = _engine()
    view = _view("charge_2400", **CHARGING)
    e.set_live(True, 0.0, [view])
    results = _run(e, view, Plan.HOLD, 500.0, 0.0, 40.0, every=1.0)
    reasons = {r.reason.code for r in results}
    assert ReasonCode.CHARGING_SOLAR not in reasons
    powers = [r.setpoint for r in results]
    assert powers[0] == 0 or all(p == 0 for p in powers[1:])
    assert all(p == 0 for p in powers[2:])


def test_restart_while_charging_with_a_surplus_continues_as_solar_charging() -> None:
    e = _engine()
    view = _view("charge_2400", **{**CHARGING, "inputLimit": 300, "gridInputPower": 300})
    e.set_live(True, 0.0, [view])
    results = _run(e, view, Plan.HOLD, -300.0, 0.0, 30.0, every=1.0)
    assert any(r.reason.code is ReasonCode.CHARGING_SOLAR for r in results)
