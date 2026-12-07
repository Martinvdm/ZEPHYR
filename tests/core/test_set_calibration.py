"""A set that calibrates by itself (socStatus 1) does not deliver, at most 2 hours."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from conftest import load_fixture
from zephyr_core.calibration import SET_CALIBRATION_MAX, SetCalibration
from zephyr_core.engine import Mode, ReasonCode, SetView, ZephyrEngine
from zephyr_core.zensdk import parse_report

T0 = datetime(2026, 12, 6, 15, 0, tzinfo=UTC)


def test_delivering_waits_while_the_set_calibrates_at_most_two_hours() -> None:
    w = SetCalibration()
    assert w.update("a", True, T0)
    assert w.update("a", True, T0 + timedelta(minutes=90))
    assert w.view("a") == {"since": T0.isoformat(), "until": (T0 + SET_CALIBRATION_MAX).isoformat()}
    assert not w.update("a", True, T0 + SET_CALIBRATION_MAX)
    assert not w.update("a", False, T0 + timedelta(hours=3))
    assert w.view("a") is None
    assert w.update("a", True, T0 + timedelta(hours=4))  # a new episode starts again


def test_a_calibrating_set_does_not_deliver() -> None:
    e = ZephyrEngine(mode=Mode.FAST_DISCHARGE)
    report = parse_report(load_fixture("deliver_760"))
    r = e.step(0, [SetView("a", 1, report, True, calibrating=True)])
    assert r.setpoint == 0
    assert r.reason.code is ReasonCode.CALIBRATING


def test_a_calibrating_set_may_still_charge() -> None:
    e = ZephyrEngine(mode=Mode.FAST_CHARGE)
    report = parse_report(load_fixture("charge_2400"))
    r = e.step(0, [SetView("a", 1, report, True, calibrating=True)])
    assert r.setpoint > 0


# --- OPDRACHT-kalibratie-duur-vastleggen ------------------------------------------------------


def _report(name: str, soc: float | None = None) -> object:
    report = parse_report(load_fixture(name))
    return report if soc is None else replace(report, soc=soc)


def test_a_period_is_kept_with_duration_soc_and_packs() -> None:
    w = SetCalibration()
    standby = _report("standby", 97)
    assert w.update("a", True, T0, standby)
    for minute in range(1, 47):
        w.update("a", True, T0 + timedelta(minutes=minute), _report("charge_2400", 98))
    assert not w.update("a", False, T0 + timedelta(minutes=47), _report("standby", 100))
    [period] = w.periods["a"]
    assert period["duration_min"] == 47
    assert period["ended"] == "done"
    assert period["waited_min"] == 47
    assert (period["soc_start"], period["soc_end"]) == (97, 100)
    assert period["activity_start"] == "standby"
    assert period["kwh_charged"] > 0
    assert len(period["packs_start"]) == standby.pack_count
    assert {"soc", "state", "power", "max_vol", "min_vol"} <= set(period["packs_start"][0])
    assert "serial" not in period["packs_start"][0]
    assert [e for e, _, _ in w.take_events()] == ["set_calibration_start", "set_calibration_end"]
    assert w.view("a") is None


def test_longer_than_the_maximum_waits_two_hours_and_ends_at_socstatus_0() -> None:
    w = SetCalibration()
    w.update("a", True, T0, _report("standby"))
    assert not w.update("a", True, T0 + timedelta(minutes=150), _report("standby"))
    w.update("a", False, T0 + timedelta(minutes=170), _report("standby"))
    [period] = w.periods["a"]
    assert (period["duration_min"], period["waited_min"], period["ended"]) == (170, 120, "done")


def test_offline_past_the_maximum_ends_as_timeout_and_short_as_offline() -> None:
    w = SetCalibration()
    w.update("a", True, T0, _report("standby"))
    w.update("a", True, T0 + timedelta(minutes=130), _report("standby"))
    w.update("a", False, T0 + timedelta(minutes=131), None, online=False)
    assert "a" not in w.periods  # a short blip is no end
    w.update("a", False, T0 + timedelta(minutes=142), None, online=False)
    assert w.periods["a"][-1]["ended"] == "timeout"
    assert w.periods["a"][-1]["duration_min"] == 130
    w.update("b", True, T0, _report("standby"))
    w.update("b", False, T0 + timedelta(minutes=5), None, online=False)
    w.update("b", False, T0 + timedelta(minutes=16), None, online=False)
    assert w.periods["b"][-1]["ended"] == "offline"


def test_a_restart_of_ha_goes_on_with_the_old_start() -> None:
    w = SetCalibration()
    w.update("a", True, T0, _report("standby", 97))
    w.update("a", True, T0 + timedelta(minutes=20), _report("standby", 98))
    stored = w.export()
    after = SetCalibration()
    after.restore(stored)
    assert after.view("a") is None  # not before the set confirms it
    after.update("a", False, T0 + timedelta(minutes=22), None, online=False)  # no report yet
    assert after.update("a", True, T0 + timedelta(minutes=23), _report("standby", 98))
    assert after.view("a") == {"since": T0.isoformat(), "until": (T0 + SET_CALIBRATION_MAX).isoformat()}
    after.update("a", False, T0 + timedelta(minutes=40), _report("standby", 100))
    [period] = after.periods["a"]
    assert (period["start"], period["duration_min"], period["soc_start"]) == (T0.isoformat(), 40, 97)


def test_the_set_reports_before_the_store_is_read() -> None:
    w = SetCalibration()
    w.update("a", True, T0, _report("standby", 97))
    stored = w.export()
    after = SetCalibration()
    after.update("a", True, T0 + timedelta(minutes=10), _report("standby"))
    after.restore(stored)
    after.update("a", False, T0 + timedelta(minutes=30), _report("standby"))
    assert after.periods["a"][-1]["start"] == T0.isoformat()


def test_ended_while_ha_was_away() -> None:
    w = SetCalibration()
    w.update("a", True, T0, _report("standby"))
    w.update("a", True, T0 + timedelta(minutes=15), _report("standby"))
    after = SetCalibration()
    after.restore(w.export())
    after.update("a", False, T0 + timedelta(minutes=30), _report("standby"))
    assert after.periods["a"][-1]["ended"] == "restart"
    assert after.periods["a"][-1]["duration_min"] == 15


def test_at_most_twenty_periods_and_the_stats() -> None:
    w = SetCalibration()
    for n in range(25):
        start = T0 + timedelta(hours=3 * n)
        w.update("a", True, start, _report("standby"))
        w.update("a", False, start + timedelta(minutes=30 + n), _report("standby"))
    assert len(w.periods["a"]) == 20
    after = SetCalibration()
    after.restore(w.export())
    assert len(after.periods["a"]) == 20
    stats = after.stats("a")
    assert stats["count"] == 20
    assert stats["max_min"] == 54
    assert stats["median_min"] == 44  # 35..54
    assert stats["last"]["duration_min"] == 54
    assert SetCalibration().stats("a") == {"count": 0, "median_min": None, "max_min": None, "last": None}
