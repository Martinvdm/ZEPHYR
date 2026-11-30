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
    return replace(r, soc=soc, battery_power_ac=power, min_soc=10.0, max_soc=100.0)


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
