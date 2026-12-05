"""Quarter peak shaving for the Flemish capacity tariff (OPDRACHT-capaciteitstarief §2–§3, §10)."""

from __future__ import annotations

import pytest

from conftest import load_fixture
from zephyr_core.engine import Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.forecast_plan import grid_limits_for
from zephyr_core.peak import QUARTER_S, PeakShaver
from zephyr_core.planner import Action as Plan
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report

T0 = QUARTER_S * 2_000_000  # a clock quarter


def _run(p: PeakShaver, start: float, seconds: float, grid_w: float, month: str = "2026-12", step: float = 2.0) -> float:
    t = start
    while t < start + seconds:
        p.observe(t, month, grid_w)
        t += step
    return t


def test_a_quarter_closes_with_its_average_and_sets_the_month_peak() -> None:
    p = PeakShaver(enabled=True)
    t = _run(p, T0, QUARTER_S, 4000)
    p.observe(t, "2026-12", 0)
    assert p.last is not None
    assert p.last.avg_kw == pytest.approx(4.0, abs=0.01)
    assert p.month_peak_kw == pytest.approx(4.0, abs=0.01)
    assert p.quarter_start == T0 + QUARTER_S


def test_export_later_in_the_quarter_does_not_take_import_away() -> None:
    p = PeakShaver(enabled=True)
    t = _run(p, T0, 300, 12000)  # 1 kWh in 5 minutes
    t = _run(p, t, QUARTER_S - 300, -5000)
    p.observe(t, "2026-12", 0)
    assert p.last is not None
    assert p.last.avg_kw == pytest.approx(4.0, abs=0.02)


def test_no_limit_while_the_quarter_stays_well_under_the_target() -> None:
    p = PeakShaver(enabled=True)
    _run(p, T0, 300, 1000)
    assert p.ceiling(T0 + 300, 1000, 0) is None
    assert not p.acted


def test_the_ceiling_spreads_what_is_left_over_the_rest_of_the_quarter() -> None:
    p = PeakShaver(enabled=True)
    _run(p, T0, 300, 6000)  # 0.5 kWh in 5 minutes
    ceiling = p.ceiling(T0 + 300, 2000, 0)
    # Target 2.5 kW, aimed at 2.4 kW: 0.6 kWh per quarter, 0.1 kWh left for 600 s = 600 W.
    assert ceiling == pytest.approx(600 - 2000, abs=25)  # the last 2 s are not counted yet
    assert p.acted and not p.missed


def test_it_keeps_acting_until_the_quarter_ends() -> None:
    p = PeakShaver(enabled=True)
    _run(p, T0, 300, 6000)
    assert p.ceiling(T0 + 300, 2000, 0) is not None
    # The battery now delivers: the forecast drops, the ceiling stays (no flapping).
    assert p.ceiling(T0 + 302, 500, -1500) is not None


def test_a_used_up_budget_is_missed_and_aims_at_grid_zero() -> None:
    p = PeakShaver(enabled=True)
    _run(p, T0, 300, 9000)  # 0.75 kWh: over 0.6 kWh already
    ceiling = p.ceiling(T0 + 300, 3000, -500)
    assert p.missed
    assert ceiling == pytest.approx(-3500)


def test_the_automatic_target_follows_the_month_peak_and_resets_next_month() -> None:
    p = PeakShaver(enabled=True)
    assert p.target_kw() == 2.5
    t = _run(p, T0, QUARTER_S, 3600)
    p.observe(t, "2026-12", 0)
    assert p.target_kw() == pytest.approx(3.6, abs=0.01)
    p.meter_month_peak_kw = 4.1
    assert p.target_kw() == 4.1
    p.observe(t + 2, "2027-01", 0)
    assert p.target_kw() == 2.5
    assert p.months["2026-12"] == pytest.approx(4.1)


def test_a_fixed_target_is_at_least_the_billed_minimum() -> None:
    p = PeakShaver()
    p.configure(True, 3.5)
    assert p.target_kw() == 3.5
    p.configure(True, 1.0)
    assert p.target_kw() == 2.5
    p.configure(True, None)
    assert p.fixed_target_kw is None


def test_off_gives_no_ceiling() -> None:
    p = PeakShaver(enabled=False)
    _run(p, T0, 300, 9000)
    assert p.ceiling(T0 + 300, 9000, 0) is None


def test_the_acted_quarters_are_counted_and_kept_over_a_restart() -> None:
    p = PeakShaver(enabled=True)
    _run(p, T0, 300, 6000)
    p.ceiling(T0 + 300, 2000, 0)
    t = _run(p, T0 + 300, QUARTER_S - 300, 600)
    p.observe(t, "2026-12", 0)
    assert p.shaved_count == 1 and p.exceeded_count == 0
    assert p.events[-1]["avg_kw"] == pytest.approx(2.4, abs=0.02)
    q = PeakShaver()
    q.restore(p.dump())
    assert q.month == "2026-12" and q.shaved_count == 1
    assert q.month_peak_kw == pytest.approx(p.month_peak_kw)
    view = q.view()
    assert view["month"]["avg12_kw"] == pytest.approx(2.5, abs=0.02)


def test_the_planner_charges_under_the_target() -> None:
    limits = grid_limits_for(35, 90, False, None, peak_kw=3.0)
    assert limits[-1].kw == 3.0
    assert len(grid_limits_for(35, 90, False, None)) == 1


# --- the engine -------------------------------------------------------------------------------


def _view(fixture: str = "report_standby") -> SetView:
    data = load_fixture(fixture.removeprefix("report_"))
    return SetView("a", 1, parse_report(data), True)


def _engine(peak: bool = True, target: float | None = None) -> ZephyrEngine:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=95), Mode.FORECAST)
    e.wall_of = lambda now: T0 + now
    e.peak.configure(peak, target)
    return e


def _steps(e: ZephyrEngine, until: float, plan: Plan | None, grid: float, view: SetView | None = None):  # type: ignore[no-untyped-def]
    r = None
    t = 0.0
    while t <= until:
        e.p1_reported(t, grid)
        r = e.step(t, [view or _view()], plan_action=plan)
        t += 2
    return r


def test_hold_delivers_when_the_quarter_would_end_above_the_target() -> None:
    r = _steps(_engine(), 60, Plan.HOLD, 4000)
    assert r.reason.code is ReasonCode.PEAK_SHAVING
    assert r.setpoint < -1000
    assert "kwartier onder 2.5 kW" in r.reason.text("nl")


def test_without_peak_shaving_hold_does_not_deliver() -> None:
    r = _steps(_engine(peak=False), 60, Plan.HOLD, 4000)
    assert r.reason.code is ReasonCode.PLAN_HOLD
    assert r.setpoint == 0


def test_grid_charging_is_lowered_and_keeps_its_reason() -> None:
    # The set charges 2400 W, the house uses 1500 W: 3.9 kW on the grid, target 3 kW.
    r = _steps(_engine(target=3.0), 30, Plan.CHARGE, 3900, _view("charge_2400"))
    assert r.reason.code is ReasonCode.PLAN_CHARGE
    assert r.reason.params.get("peak") == 3.0
    assert 1000 <= r.setpoint <= 1500


def test_a_low_house_load_leaves_charging_at_full_power() -> None:
    r = _steps(_engine(target=5.0), 30, Plan.CHARGE, 300)
    assert r.reason.code is ReasonCode.PLAN_CHARGE
    assert r.setpoint == 2400


# --- step 5: the planner (OPDRACHT-capaciteitstarief §4) ---------------------------------------


def test_the_planner_keeps_charge_for_an_hour_above_the_target() -> None:
    from zephyr_core.planner import Action as A
    from zephyr_core.planner import Battery, Slot, plan

    slots = [Slot(1.0, 0.35, 0.05, 0.5, 0.0), Slot(1.0, 0.30, 0.05, 4.5, 0.0)]
    free = Battery(2.0, 2.4, 2.4, 1.0, 1.0)
    assert plan(slots, free, 2.0).actions[0] is A.DELIVER  # the dearer hour first
    shaving = Battery(2.0, 2.4, 2.4, 1.0, 1.0, peak_kw=2.5, peak_eur_per_kw=5.0)
    result = plan(slots, shaving, 2.0)
    assert result.actions[0] is A.HOLD and result.actions[1] is A.DELIVER
    assert result.steps[1].grid_import == pytest.approx(2.5, abs=0.06)


def test_the_peak_reserve_comes_on_top_of_the_buffer() -> None:
    from zephyr_core.forecast_plan import BatteryInput

    b = BatteryInput(10.0, 50.0, 10.0, 90.0, 2.4, 2.4, buffer=10.0, peak_reserve_kwh=2.0, peak_kw=3.0, peak_eur_per_kw=4.9)
    assert b.reserve_kwh == pytest.approx(3.0)
    battery = b.battery()
    assert battery.reserve_kwh == pytest.approx(3.0) and battery.peak_kw == 3.0 and battery.peak_eur_per_kw == 4.9
    assert BatteryInput(10.0, 50.0, 10.0, 30.0, 2.4, 2.4, peak_reserve_kwh=5.0).reserve_kwh == pytest.approx(2.0)


# --- step 6: what the card shows (§6, §10) --------------------------------------------------------


def test_the_card_shows_what_shaving_saved_and_the_last_quarter_that_went_over() -> None:
    from zephyr_core.peak import panel_view

    p = PeakShaver(enabled=True)
    _run(p, T0, 300, 6000)
    p.ceiling(T0 + 300, 2000, 0)
    p.applied(0, -1500)  # the battery delivered 1.5 kW extra for the rest of the quarter
    t = _run(p, T0 + 300, QUARTER_S - 300, 600)
    p.observe(t, "2026-12", 0)
    # Second quarter: over the target, the battery was empty.
    _run(p, t, 300, 9000)
    p.limit_reason = "empty"
    p.ceiling(t + 300, 9000, 0)
    t2 = _run(p, t + 300, QUARTER_S - 300, 3000)
    p.observe(t2, "2026-12", 0)
    tariff = {"eur_per_kw_year": 57.1, "incl_vat": False, "eur_per_kw_month": 57.1 * 1.06 / 12}
    card = panel_view(p.view(), tariff)
    assert card["shaved"]["count"] == 1 and card["exceeded"] == 1
    assert card["month"]["peak_kw"] == pytest.approx(5.0, abs=0.02)
    assert card["shaved"]["without_kw"] >= card["shaved"]["with_kw"]
    failed = card["failed"]
    assert failed is not None and failed["reason"] == "empty" and failed["peak_kw"] == pytest.approx(5.0, abs=0.02)
    assert failed["cost_eur_year"] == pytest.approx((5.0 - 2.5) * 57.1 * 1.06 / 12, abs=0.1)
    assert card["quarter"]["target_kw"] == card["target_kw"]


def test_the_engine_says_why_a_quarter_could_not_be_held() -> None:
    e = _engine()
    _steps(e, 60, Plan.HOLD, 9000)
    assert e.peak.limit_reason == "max_power"  # the set delivers its maximum (2400 W)


# --- the capacity tariff on the bill (Bjorn 5-12: a line of its own) ---------------------------


def test_capacity_costs_floor_each_month_and_average_the_known_ones() -> None:
    from zephyr_core.peak import capacity_costs

    view = {
        "months": {"2026-10": 2.0, "2026-11": 4.0},
        "month": {"month": "2026-12", "peak_kw": 3.0, "without_kw": 4.5},
    }
    per_month = 60.0 * 1.06 / 12
    c = capacity_costs(view, per_month, 2026)
    # 2.0 counts as 2.5 (per month, P5b §4): (2.5 + 4.0 + 3.0) / 3.
    assert c["avg_kw"] == pytest.approx(3.1667, abs=1e-3)
    assert c["eur"] == pytest.approx(3.1667 * per_month, abs=0.01)
    assert c["eur_no_battery"] == pytest.approx((2.5 + 4.0 + 4.5) / 3 * per_month, abs=0.01)
    # October 2.5; November (2.5 + 4) / 2; December the above.
    assert c["year_eur"] == pytest.approx((2.5 + 3.25 + 3.1667) * per_month, abs=0.02)
    assert capacity_costs({"months": {}, "month": {"month": "2026-12", "peak_kw": 0.0}}, per_month, 2026)["avg_kw"] == 2.5


def test_the_bill_adds_the_capacity_tariff_as_a_line() -> None:
    from datetime import date, timedelta

    from zephyr_core.bill import bill
    from zephyr_core.costs import Tariffs, summarize

    today = date(2026, 12, 15)
    days = {}
    d = date(2026, 11, 20)
    while d < today:
        days[d.isoformat()] = {
            "quarters": 96,
            "priced": 96,
            "cost": 2.0,
            "cost_no_battery": 2.5,
            "import_kwh": 8.0,
            "export_kwh": 1.0,
            "fixed": 1.0,
        }
        d += timedelta(days=1)
    month = summarize(days, today.replace(day=1), today, Tariffs())
    year = summarize(days, today.replace(month=1, day=1), today, Tariffs())
    capacity = {"avg_kw": 3.0, "eur": 15.9, "eur_no_battery": 19.0, "year_eur": 180.0}
    without = bill(days, today, 0.5, month, year, 10.0, None)
    with_cap = bill(days, today, 0.5, month, year, 10.0, None, capacity)
    assert with_cap["capacity_month"] == 15.9 and with_cap["capacity_avg_kw"] == 3.0
    assert with_cap["expected"] == pytest.approx(without["expected"] + 15.9)
    assert with_cap["expected_no_battery"] == pytest.approx(without["expected_no_battery"] + 19.0)
    assert with_cap["year"]["capacity"] == 180.0
    assert with_cap["year"]["total"] == pytest.approx(without["year"]["total"] + 180.0)
    assert without["capacity_month"] is None and without["year"]["capacity"] is None
