"""The twin keeps its own state of charge (OPDRACHT-tweeling-soc-profiel §2.1, §2.2)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from conftest import load_fixture
from zephyr_core.energy_counters import ETA_IN, ETA_OUT
from zephyr_core.engine import Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.models import SetReport
from zephyr_core.settings import Settings
from zephyr_core.twin import TwinSet
from zephyr_core.zensdk import parse_report

CAP = 8.16


def _real(soc: float, power: float = 0.0) -> SetReport:
    """The real set: standing still at ``soc`` (another system drives it)."""
    r = parse_report(load_fixture("standby"))
    return replace(r, soc=soc, battery_power_ac=power, ac_exchange=power, min_soc=10.0, max_soc=100.0)


def _deliver(twin: TwinSet, now: float, watts: int) -> None:
    twin.apply(now, {"acMode": 2, "outputLimit": watts, "inputLimit": 0, "smartMode": 1})


def test_twin_runs_empty_while_the_real_set_stands_still() -> None:
    twin = TwinSet(Settings(), capacity_kwh=CAP)
    real = _real(75.0)
    twin.view(real, 0.0)
    _deliver(twin, 0.0, 600)
    t = 0.0
    while t < 12 * 3600:
        t += 60
        twin.view(real, t)
    # Down to 0 % without the engine stopping it here; 75 % of 8.16 kWh × η_out out at the AC side.
    assert twin.energy_kwh == pytest.approx(0.0, abs=1e-6)
    assert twin.delivered_wh / 1000 == pytest.approx(0.75 * CAP * ETA_OUT, rel=0.01)
    assert twin.view(real, t + 1).soc == pytest.approx(0.0, abs=0.01)


def test_engine_stops_delivering_when_the_twin_is_empty() -> None:
    """The real set stays at 75 %; the twin delivers 600 W and stops at min_SOC (10 %)."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    e.enable_twin()
    e.day_of = lambda _now: "2026-11-29"
    real = SetView("a", 1, _real(75.0), True, capacity_kwh=CAP)
    reasons = []
    t = 0.0
    while t < 12 * 3600:
        e.p1_reported(t, 600.0)  # the house asks 600 W (the real set gives nothing)
        r = e.step(t, [real])
        reasons.append(r.reason.code)
        t += 10
    summary = e.twin_summary()
    assert summary is not None
    assert summary["soc_twin"] == pytest.approx(10.0, abs=1.0)
    delivered = summary["days"][-1]["delivered_wh_zephyr"] / 1000
    assert delivered == pytest.approx((0.75 - 0.10) * CAP * ETA_OUT, rel=0.05)
    assert reasons[-1] is ReasonCode.EMPTY
    assert summary["empty_s_24h"] > 3600


def test_twin_follows_the_real_set_when_both_do_the_same() -> None:
    twin = TwinSet(Settings(), capacity_kwh=CAP)
    soc = 60.0
    twin.view(_real(soc), 0.0)
    _deliver(twin, 0.0, 500)
    t = 0.0
    while t < 24 * 3600 and soc > 15:
        t += 60
        soc -= 500 * 60 / 3600 / 1000 / ETA_OUT / CAP * 100
        twin.view(_real(soc, -500), t)
    assert twin.soc == pytest.approx(soc, abs=2.0)


def test_resync_when_the_real_set_is_full_and_at_midnight() -> None:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    e.enable_twin()
    day = ["2026-11-29"]
    e.day_of = lambda _now: day[0]
    e.clock = lambda: "2026-11-29T12:00:00+00:00"
    e.p1_reported(0, 0.0)
    e.step(0, [SetView("a", 1, _real(50.0), True, capacity_kwh=CAP)])
    twin = e._twins["a"]  # type: ignore[index]
    twin.energy_kwh = 0.3 * CAP  # drifted
    e.p1_reported(10, 0.0)
    e.step(10, [SetView("a", 1, _real(100.0), True, capacity_kwh=CAP)])
    assert twin.soc == pytest.approx(100.0)
    assert twin.resyncs[-1]["reason"] == "full"
    assert twin.resyncs[-1]["twin_kwh"] == pytest.approx(0.3 * CAP, abs=0.01)

    twin.energy_kwh = 0.2 * CAP
    day[0] = "2026-11-30"
    e.p1_reported(20, 0.0)
    e.step(20, [SetView("a", 1, _real(80.0), True, capacity_kwh=CAP)])
    assert twin.resyncs[-1]["reason"] == "midnight"
    assert twin.soc == pytest.approx(80.0)
    summary = e.twin_summary()
    assert summary is not None
    first = summary["days"][0]
    assert first["day"] == "2026-11-29" and first["complete"] is True
    assert summary["days"][-1]["complete"] is False


def test_day_comparison_corrects_for_the_difference_in_content() -> None:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    e.enable_twin()
    e.day_of = lambda _now: "2026-11-29"
    real = SetView("a", 1, _real(75.0), True, capacity_kwh=CAP)
    t = 0.0
    while t < 2 * 3600:
        e.p1_reported(t, 600.0)
        e.step(t, [real])
        t += 10
    summary = e.twin_summary()
    assert summary is not None
    today = summary["days"][-1]
    # The twin delivered, the real set did not: the twin ends emptier.
    assert today["content_kwh_measured_end"] == pytest.approx(today["content_kwh_measured_start"])
    assert today["content_diff_kwh"] == pytest.approx(-(today["delivered_wh_zephyr"] / 1000) / ETA_OUT, rel=0.05)
    assert today["import_wh_zephyr"] < today["import_wh_measured"]


def test_without_capacity_the_real_soc_stays() -> None:
    twin = TwinSet(Settings())
    view = twin.view(_real(42.0), 0.0)
    assert view.soc == 42.0
    assert twin.soc is None
    assert ETA_IN > 0


# --- OPDRACHT-tweeling-drift-dagtotalen ---------------------------------------------------------


def test_the_twin_learns_the_real_efficiency_and_stays_with_the_real_soc() -> None:
    """Real set: 8 h 700 W out, its SOC (whole %) drops as if η_out were 1.0. The twin learns that."""
    learning = TwinSet(Settings(), capacity_kwh=CAP)

    def run(twin: TwinSet, start: float, hours: float) -> tuple[float, float]:
        exact = 95.0
        twin.view(_real(exact), start)
        _deliver(twin, start, 700)
        t = start
        while t < start + hours * 3600:
            t += 10
            exact -= 700 * 10 / 3600 / 1000 / 1.0 / CAP * 100
            twin.view(_real(float(round(exact)), -700), t)
        return t, exact

    run(learning, 0.0, 8)  # an earlier evening: the learner sees the set
    twin = TwinSet(Settings(), capacity_kwh=CAP, learner=learning.learner)
    t, exact = run(twin, 86400.0, 8)
    eff = twin.efficiency(t)
    assert eff["eta_deliver_source"] == "measured" and eff["eta_deliver"] == pytest.approx(1.0, abs=0.05)
    assert twin.soc == pytest.approx(exact, abs=2.0)  # the requirement: within 2 %-points
    assert eff["eta_charge_source"] == "default" and eff["eta_charge"] == ETA_IN


def test_drift_is_followed_while_both_do_the_same() -> None:
    """The real SOC stands still (unknown efficiency, no learning) while both deliver 700 W."""
    twin = TwinSet(Settings(), capacity_kwh=CAP)
    twin.view(_real(80.0, -700), 0.0)
    _deliver(twin, 0.0, 700)
    t = 0.0
    while t < 2 * 3600:
        t += 10
        twin.view(_real(80.0, -700), t)
    assert twin.drift_pct_per_h is None  # under 3 h of the same
    while t < 4 * 3600:
        t += 10
        twin.view(_real(80.0, -700), t)
    assert twin.drift_pct_per_h == pytest.approx(-0.7 / ETA_OUT / CAP * 100, rel=0.05)


def test_the_twin_drains_the_own_use() -> None:
    twin = TwinSet(Settings(), capacity_kwh=CAP, self_use_w=20.0)
    twin.view(_real(50.0), 0.0)
    t = 0.0
    while t < 10 * 3600:
        t += 60
        twin.view(_real(50.0), t)
    assert twin.energy_kwh == pytest.approx(0.5 * CAP - 0.2, abs=0.005)


def test_today_continues_after_a_restart() -> None:
    """§B: the day keeps its content at 00:00 and what happened before the restart."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    e.enable_twin()
    e.day_of = lambda _now: "2026-12-04"
    real = SetView("a", 1, _real(50.0), True, capacity_kwh=CAP)
    e.p1_reported(0.0, 0.0)
    e.step(0.0, [real])
    kept = e.twin_export()
    assert kept is not None and kept["today"]["day"] == "2026-12-04"
    kept["today"].update(content_kwh_measured_start=8.0, content_kwh_zephyr_start=8.0, charged_wh_zephyr=5000.0)
    kept["days"] = [{"day": "2026-12-03", "complete": True, "import_wh_measured": 1.0}]
    kept["resyncs"] = [{"at": "2026-12-04T05:15:00+00:00", "reason": "full", "twin_kwh": 7.9, "real_kwh": 8.0}]
    again = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    again.enable_twin()
    again.day_of = lambda _now: "2026-12-04"
    again.twin_restore(kept)
    again.p1_reported(0.0, 0.0)
    again.step(1.0, [real])
    summary = again.twin_summary()
    assert summary is not None
    today = summary["days"][-1]
    assert today["day"] == "2026-12-04" and today["restarted"] is True
    assert today["content_kwh_zephyr_start"] == 8.0 and today["charged_wh_zephyr"] == pytest.approx(5000.0, abs=1.0)
    assert summary["days"][0]["day"] == "2026-12-03"
    assert summary["resyncs"][0]["reason"] == "full"
    assert summary["sets"][0]["set"] == 1 and summary["sets"][0]["eta_deliver_source"] == "default"
    # The restart was on an earlier day: that day is kept as it was.
    later = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    later.enable_twin()
    later.day_of = lambda _now: "2026-12-05"
    later.twin_restore(kept)
    later.p1_reported(0.0, 0.0)
    later.step(1.0, [real])
    days = later.twin_summary()["days"]  # type: ignore[index]
    assert [d["day"] for d in days] == ["2026-12-03", "2026-12-04", "2026-12-05"] and days[1]["restarted"] is True


def test_a_fresh_twin_runs_as_the_real_set_does() -> None:
    """After a restart in shadow: the twin starts at the real set's 1 805 W, not at 0 W (4-12: 14 s idle at 2 kW)."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    e.enable_twin()
    real = SetView("a", 1, _real(60.0, -1805), True, capacity_kwh=CAP)
    reasons = []
    for t in range(15):
        e.p1_reported(float(t), 300.0 + (t % 2))  # the house takes 2.1 kW, the real set 1.8 kW of it
        r = e.step(float(t), [real], report_age=0.5)
        reasons.append((r.setpoint, r.reason.code))
    assert all(sp <= -1800 for sp, _ in reasons), reasons
    assert ReasonCode.IDLE_SMALL not in {code for _, code in reasons}


def test_the_saving_in_euros_values_the_difference_in_content() -> None:
    """OPEN 2.13: the twin imports less by emptying the battery; valued at €0.25 × 0.9 per kWh
    left behind, its corrected cost is higher than its grid cost."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), mode=Mode.ZERO_METER)
    e.enable_twin()
    e.day_of = lambda _now: "2026-11-29"
    real = SetView("a", 1, _real(75.0), True, capacity_kwh=CAP)
    t = 0.0
    while t < 2 * 3600:
        e.p1_reported(t, 600.0)
        e.step(t, [real])
        t += 10
    price = 0.25
    e.add_twin_cost(e.tally_measured.import_wh / 1000 * price, e.tally_virtual.import_wh / 1000 * price)
    e.twin_content_value = price * 0.9
    e.p1_reported(t, 600.0)
    e.step(t, [real])
    summary = e.twin_summary()
    assert summary is not None
    today = summary["days"][-1]
    assert today["cost_eur_zephyr"] < today["cost_eur_measured"]
    expected = today["cost_eur_zephyr"] - today["content_diff_kwh"] * price * 0.9
    assert today["cost_eur_zephyr_corrected"] == pytest.approx(expected, abs=1e-3)
    assert today["cost_eur_zephyr_corrected"] > today["cost_eur_zephyr"]
    assert today["saving_eur"] == pytest.approx(today["cost_eur_measured"] - expected, abs=1e-3)
