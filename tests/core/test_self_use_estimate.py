"""OPDRACHT-herstart-standby §3: the set's own use."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from zephyr_core.cost_checks import energy_balance
from zephyr_core.planner import Action, Battery, Slot, step
from zephyr_core.self_use import Measurement, phase_watts, snapshot
from zephyr_core.self_use_estimate import estimate


def _day(day: str, raw: float, quarters: int = 96, full: bool = False) -> dict:  # type: ignore[type-arg]
    return {"day": day, "difference_raw_kwh": raw, "quarters": quarters, "full": full}


def test_drift_and_its_correction_at_full_cancel_out() -> None:
    """Bjorn 1–3-12: +0.90, +0.73 and −0.87 at the full charge: the mean, not 33 W."""
    days = [_day("2026-11-30", 0.3), _day("2026-12-01", 0.9), _day("2026-12-02", 0.73), _day("2026-12-03", -0.87, full=True)]
    out = estimate(days, 11.04)
    assert out["estimated_w"] == pytest.approx((0.3 + 0.9 + 0.73 - 0.87) * 1000 / 96, abs=0.1)
    assert 5 <= out["estimated_w"] <= 15


def test_no_full_charge_no_estimate() -> None:
    """Only drift days: the BMS has not set its SOC right yet; no estimate."""
    out = estimate([_day(f"2026-11-2{i}", 0.8) for i in range(5)], 11.04)
    assert out["estimated_w"] is None and out["reason"] == "no_full_charge"


def test_a_day_outside_the_band_does_not_count() -> None:
    days = [_day("a", 0.4), _day("b", 3.0), _day("c", 0.2, full=True), _day("d", 0.3)]
    out = estimate(days, 11.04)
    assert out["days_used"] == 3 and out["estimated_w"] == pytest.approx(0.9 * 1000 / 72, abs=0.1)


def test_fewer_than_three_valid_days_no_estimate() -> None:
    out = estimate([_day("a", 0.8, full=True), _day("b", 0.8), _day("c", 0.8, quarters=60)], 7.68)
    assert out["estimated_w"] is None and out["reason"] == "too_few_days"


def test_hold_for_10_hours_with_33_w_drops_0_33_kwh() -> None:
    battery = Battery(10.0, 2.4, 2.4, drain_kw=0.033)
    energy = 5.0
    for _ in range(40):
        energy = step(Slot(0.25, 0.3, 0.1, 0.0, 0.0), battery, energy, Action.HOLD).energy_after
    assert 5.0 - energy == pytest.approx(0.33)


def _records(day: datetime, charged: float, delivered: float, soc_start: float, soc_end: float) -> list[dict]:  # type: ignore[type-arg]
    out = []
    for q in range(96):
        out.append(
            {
                "start": (day + timedelta(minutes=15 * q)).isoformat(),
                "charge_kwh": charged / 96,
                "discharge_kwh": delivered / 96,
                "soc": soc_start + (soc_end - soc_start) * q / 95,
            }
        )
    return out


def test_balance_of_2_12_with_33_w_is_not_suspect() -> None:
    # 2-12: charged 8.278, delivered 2.991, SOC change +3.754 kWh (difference 0.729 without own use).
    capacity = 7.68 * 2
    rec = _records(datetime(2026, 12, 2, tzinfo=UTC), 8.278, 2.991, 40.0, 40.0 + 3.754 / capacity * 100)
    before = energy_balance(rec, capacity, 0.93, 0.93, UTC)[0]
    after = energy_balance(rec, capacity, 0.93, 0.93, UTC, self_use_w=33.0)[0]
    assert before["difference_kwh"] == pytest.approx(0.729, abs=0.01)
    assert abs(after["difference_kwh"]) < 0.2 and not after["suspect"]
    assert after["full"] is False
    assert after["difference_raw_kwh"] == before["difference_kwh"]


def test_measurement_of_only_zeros_is_not_valid() -> None:
    m = Measurement(60, "2026-11-29T10:00:00")
    zero = snapshot(0.0, {}, 5.0)
    end = snapshot(3600.0, {}, 5.0)
    m.results["a"] = {"standby": phase_watts(zero, end), "awake": phase_watts(zero, end)}
    m.finished = "2026-11-29T12:00:00"
    summary = m.summary()
    assert summary["complete"] is False and summary["reason"] == "no_data"


def test_full_charge_day_is_not_suspect() -> None:
    capacity = 11.04
    rec = _records(datetime(2026, 12, 3, tzinfo=UTC), 4.5, 0.8, 60.0, 100.0)
    day = energy_balance(rec, capacity, 0.93, 0.93, UTC)[0]
    assert day["full"] is True and day["suspect"] is False
