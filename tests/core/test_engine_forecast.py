"""Mode Dynamic Forecasting: the engine carries out the planner's action (SPEC-planner §7)."""

from __future__ import annotations

from conftest import load_fixture
from zephyr_core.engine import Action, Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.planner import Action as Plan
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report


def _view(fixture: str = "deliver_760", **props: int) -> SetView:
    data = load_fixture(fixture)
    data["properties"].update(props)
    return SetView("a", 1, parse_report(data), True)


def _engine() -> ZephyrEngine:
    return ZephyrEngine(Settings(min_soc=10, max_soc=95), Mode.FORECAST)


def _step(e: ZephyrEngine, t: float, plan: Plan | None, grid: float = 300.0, view: SetView | None = None):  # type: ignore[no-untyped-def]
    e.p1_reported(t, grid)
    return e.step(t, [view or _view()], plan_action=plan)


def test_charge_at_full_power_from_the_start() -> None:
    e = _engine()
    r = _step(e, 0, Plan.CHARGE)
    assert r.reason.code is ReasonCode.PLAN_CHARGE
    assert r.setpoint == 2400
    assert r.action is Action.CHARGE
    assert "laadt 2400 W uit het net" in r.reason.text("nl")


def test_charge_keeps_going_10_s_after_the_plan_stops_then_pauses_2_minutes() -> None:
    e = _engine()
    _step(e, 0, Plan.CHARGE)
    r = _step(e, 5, Plan.DELIVER)
    assert r.reason.code is ReasonCode.PLAN_CHARGE  # within 10 s: keep charging
    r = _step(e, 11, Plan.DELIVER)
    assert r.reason.code is not ReasonCode.PLAN_CHARGE
    assert r.setpoint <= 0
    # Back to L within 2 minutes: wait, without delivering.
    r = _step(e, 60, Plan.CHARGE)
    assert r.reason.code is ReasonCode.PLAN_CHARGE_WAIT
    assert r.setpoint <= 0
    assert "pauze van 2 minuten" in r.reason.text("nl")
    r = _step(e, 11 + 121, Plan.CHARGE)
    assert r.reason.code is ReasonCode.PLAN_CHARGE


def test_full_battery_with_plan_charge_holds() -> None:
    e = _engine()
    r = _step(e, 0, Plan.CHARGE, view=_view(electricLevel=95))
    assert r.setpoint <= 0
    assert r.reason.code is not ReasonCode.PLAN_CHARGE


def test_hold_does_not_deliver() -> None:
    e = _engine()
    for t in range(0, 20, 2):
        r = _step(e, t, Plan.HOLD, grid=800)
    assert r.setpoint == 0
    assert r.reason.code is ReasonCode.PLAN_HOLD
    assert r.action is Action.HOLD


def test_hold_still_charges_from_solar_surplus() -> None:
    e = _engine()
    for t in range(0, 50, 2):  # a surplus starts after solar_start_window (30 s)
        r = _step(e, t, Plan.HOLD, grid=-1500, view=_view(packInputPower=0, outputHomePower=0, outputLimit=0, acMode=1))
    assert r.setpoint > 0
    assert r.reason.code is ReasonCode.CHARGING_SOLAR


def test_deliver_and_no_plan_are_zero_on_the_meter() -> None:
    for plan in (Plan.DELIVER, None):
        e = _engine()
        for t in range(0, 20, 2):
            r = _step(e, t, plan, grid=300)
        assert r.setpoint < 0
        assert r.reason.code is ReasonCode.DELIVERING


def test_export_at_full_power_but_not_right_after_grid_charging() -> None:
    e = _engine()
    r = _step(e, 0, Plan.EXPORT)
    assert r.reason.code is ReasonCode.PLAN_EXPORT and r.setpoint == -2400
    e = _engine()
    _step(e, 0, Plan.CHARGE)
    r = _step(e, 20, Plan.EXPORT)
    assert r.reason.code is not ReasonCode.PLAN_EXPORT  # grid charging stopped < 2 min ago
    r = _step(e, 20 + 121, Plan.EXPORT)
    assert r.reason.code is ReasonCode.PLAN_EXPORT


def test_export_stops_at_min_soc() -> None:
    e = _engine()
    r = _step(e, 0, Plan.EXPORT, view=_view(electricLevel=10))
    assert r.reason.code is not ReasonCode.PLAN_EXPORT
    assert r.setpoint >= 0


def test_plan_is_ignored_in_zero_meter_mode() -> None:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=95), Mode.ZERO_METER)
    r = _step(e, 0, Plan.CHARGE)
    assert r.reason.code is not ReasonCode.PLAN_CHARGE


def test_hold_after_a_charge_block_keeps_its_reason_while_the_set_stops() -> None:
    # 29-11 07:00: after L the reason flipped each second between plan_hold and idle_small
    # while the set ran down from 1 921 W to 0 W.
    e = _engine()
    for t in range(0, 40):
        _step(e, t, Plan.CHARGE, grid=2600 + t % 3, view=_view("deliver_760", gridInputPower=2390, outputHomePower=0))
    reasons = set()
    for t in range(40, 70):
        r = _step(e, t, Plan.HOLD, grid=2140 + t % 3, view=_view("deliver_760", gridInputPower=1920, outputHomePower=0))
        # A step on a report of the set in between, without a new P1 (as in HA).
        between = e.step(t + 0.5, [_view("deliver_760", gridInputPower=1920, outputHomePower=0)], plan_action=Plan.HOLD)
        if t >= 51:  # after the 10 s in which L carries on
            reasons |= {r.reason.code, between.reason.code}
            assert r.setpoint == between.setpoint == 0
    assert reasons == {ReasonCode.PLAN_HOLD}


# --- OPDRACHT-zonneladen §1.2.4: under H only store solar when it is worth more later ---------

_IDLE = {"packInputPower": 0, "outputHomePower": 0, "outputLimit": 0, "acMode": 1}


def _hold_with_value(value: tuple[float, float | None, float] | None, seconds: int = 50):  # type: ignore[no-untyped-def]
    e = _engine()
    r = None
    for t in range(0, seconds, 2):
        e.p1_reported(t, -800.0 - t % 4)
        r = e.step(t, [_view(**_IDLE)], plan_action=Plan.HOLD, solar_value=value)
    return r


def test_hold_exports_when_the_stored_kwh_is_worth_less_later() -> None:
    # Salderen + Zonnebonus: export pays €0.446, the next delivering block €0.45 × 0.86.
    r = _hold_with_value((0.446, 0.45, 0.93 * 0.93))
    assert r.setpoint == 0
    assert r.reason.code is ReasonCode.CHARGING_SOLAR_SKIPPED
    assert r.reason.params["sell"] == 0.446 and r.reason.params["value_later"] == 0.45
    assert r.reason.params["surplus"] > 700
    assert "terugleveren levert nu € 0,45 op" in r.reason.text("nl") and "later € 0,45 waard" in r.reason.text("nl")
    assert "exporting pays € 0.45 now" in r.reason.text("en")


def test_hold_without_a_delivering_block_does_not_store_solar() -> None:
    r = _hold_with_value((0.10, None, 0.86))
    assert r.setpoint == 0 and r.reason.code is ReasonCode.CHARGING_SOLAR_SKIPPED
    assert "zonne-overschot" in r.reason.text("nl") and "€" not in r.reason.text("nl")  # no delivering block: no prices


def test_hold_stores_solar_when_it_is_worth_more_later() -> None:
    r = _hold_with_value((0.10, 0.40, 0.93 * 0.93))
    assert r.setpoint > 0 and r.reason.code is ReasonCode.CHARGING_SOLAR


def test_zero_meter_has_no_value_check() -> None:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=95))
    r = None
    for t in range(0, 50, 2):
        e.p1_reported(t, -300.0 - t % 4)
        r = e.step(t, [_view(**_IDLE)], solar_value=(0.446, None, 0.86))
    assert r is not None and r.setpoint > 0  # 300 W lasting: charging


def test_a_waiting_surplus_gives_its_reason() -> None:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=95))
    r = None
    for t in range(0, 120, 2):
        e.p1_reported(t, -150.0 - t % 4)
        r = e.step(t, [_view(**_IDLE)])
    assert r is not None and r.setpoint == 0
    assert r.reason.code is ReasonCode.CHARGING_SOLAR_SKIPPED
    assert 100 <= r.reason.params["surplus"] <= 140
    assert "zonne-overschot" in r.reason.text("nl")
