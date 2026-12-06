"""A set that calibrates by itself (socStatus 1) does not deliver, at most 2 hours."""

from __future__ import annotations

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
