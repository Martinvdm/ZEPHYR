"""OPDRACHT-herstart-standby §3: the set's own use."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from zephyr_core.cost_checks import energy_balance
from zephyr_core.planner import Action, Battery, Slot, step
from zephyr_core.self_use import Measurement, phase_watts, snapshot
from zephyr_core.self_use_estimate import anchor_periods, estimate


def _day(day: str, raw: float, quarters: int = 96) -> dict:  # type: ignore[type-arg]
    return {"day": day, "difference_raw_kwh": raw, "quarters": quarters}


def test_drift_and_its_correction_over_days_not_30_w() -> None:
    """§3.4: +0.90, +0.73 and −0.87 (the full charge on day 3): summed over the days, ≈ 10–13 W."""
    out = estimate([_day("2026-12-01", 0.897), _day("2026-12-02", 0.729), _day("2026-12-03", -0.868)])
    assert out["method"] == "days"
    assert 8 <= out["estimated_w"] <= 14


def _cycle_records(start: datetime, hours: int, net_kwh: float, cycles: int) -> list[dict]:  # type: ignore[type-arg]
    """``cycles`` periods of ``hours`` between full charges, each with ``net_kwh`` more in than out."""
    out = []
    quarters = hours * 4
    for c in range(cycles):
        for q in range(quarters):
            t = start + timedelta(minutes=15 * (c * quarters + q))
            soc = 100.0 if q == 0 else 60.0
            # charged in the last quarters, delivered in the first: net ``net_kwh`` per period
            charge = 4.0 / 8 if q >= quarters - 8 else 0.0
            discharge = (4.0 - net_kwh) / 8 if 1 <= q <= 8 else 0.0
            out.append({"start": t.isoformat(), "charge_kwh": charge, "discharge_kwh": discharge, "soc": soc})
    end = start + timedelta(minutes=15 * cycles * quarters)
    out.append({"start": end.isoformat(), "charge_kwh": 0.0, "discharge_kwh": 0.0, "soc": 100.0})
    return out


def test_between_full_anchors_48_h_apart() -> None:
    """Net +0.6 kWh in (DC +4.0, SOC +3.4) in 48 h between two full charges → 12.5 W."""
    records = _cycle_records(datetime(2026, 11, 20, tzinfo=UTC), 48, 0.6, 3)
    periods = anchor_periods(records, 11.04, 1.0, 1.0, 10.0, 100.0)
    assert len(periods) == 3 and all(p["kind"] == "full" for p in periods)
    assert periods[0]["w"] == pytest.approx(12.5, abs=0.3)
    out = estimate([], periods)
    assert out["method"] == "anchors" and out["estimated_w"] == pytest.approx(12.5, abs=0.3)


def test_a_jump_moves_only_halfway() -> None:
    """After periods around 12 W a new value of 40 W goes to 26 W, not 40."""
    days = [_day(f"2026-12-0{i}", 0.96) for i in range(1, 4)]
    out = estimate(days, (), previous_w=12.0)
    assert out["raw_w"] == pytest.approx(40.0) and out["estimated_w"] == pytest.approx(26.0)


def test_fewer_than_three_days_no_estimate() -> None:
    out = estimate([_day("2026-12-01", 0.8), _day("2026-12-02", 0.8), _day("2026-12-03", 0.8, quarters=60)])
    assert out["estimated_w"] is None and out["method"] == "none"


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
    assert after["recalibrated"] is False
    assert after["difference_raw_kwh"] == before["difference_kwh"]


def test_measurement_of_only_zeros_is_not_valid() -> None:
    m = Measurement(60, "2026-11-29T10:00:00")
    zero = snapshot(0.0, {}, 5.0)
    end = snapshot(3600.0, {}, 5.0)
    m.results["a"] = {"standby": phase_watts(zero, end), "awake": phase_watts(zero, end)}
    m.finished = "2026-11-29T12:00:00"
    summary = m.summary()
    assert summary["complete"] is False and summary["reason"] == "no_data"


def test_day_with_an_anchor_is_not_suspect_but_recalibrated() -> None:
    """3-12: −0.87 kWh on the day the battery became full: explained, not suspect."""
    capacity = 11.04
    rec = _records(datetime(2026, 12, 3, tzinfo=UTC), 4.5, 0.8, 60.0, 100.0)
    day = energy_balance(rec, capacity, 0.93, 0.93, UTC)[0]
    assert day["recalibrated"] is True and day["suspect"] is False and day["soc_jump"][1] >= 99


SEVEN_DAYS = [
    ("2026-11-26", 4.777),
    ("2026-11-27", 0.304),
    ("2026-11-28", 0.112),
    ("2026-11-29", 0.276),
    ("2026-11-30", -0.134),
    ("2026-12-01", 0.455),
    ("2026-12-02", 0.729),
]


def test_first_day_and_outlier_do_not_count() -> None:
    """§3.5: the first day (4.8 kWh) drove the estimate to 39 W; without it ≈ 12 W."""
    out = estimate([_day(d, kwh) for d, kwh in SEVEN_DAYS], first_day="2026-11-26", previous_w=12.0)
    first = out["days"][0]
    assert first["used"] is False and first["why"] == "first_day"
    assert out["days_w"] == pytest.approx(12.1, abs=0.2)
    assert out["estimated_w"] == pytest.approx(12.1, abs=0.2)
    # Also not as the first day: 4.8 kWh in 24 h is above 60 W, an outlier.
    out = estimate([_day(d, kwh) for d, kwh in SEVEN_DAYS])
    assert out["days"][0]["why"] == "outlier" and out["days_w"] == pytest.approx(12.1, abs=0.2)


def _period(w: float) -> dict:  # type: ignore[type-arg]
    return {"kind": "empty", "start": "2026-11-30T17:30:00", "end": "2026-12-01T19:00:00", "hours": 25.5, "w": w}


def test_one_anchor_period_near_the_days_gives_the_mean() -> None:
    days = [_day(d, kwh) for d, kwh in SEVEN_DAYS[1:]]
    out = estimate(days, [_period(10.8)], previous_w=11.0)
    assert out["method"] == "both"
    assert out["estimated_w"] == pytest.approx((12.1 + 10.8) / 2, abs=0.2)


def test_one_anchor_period_far_from_the_days_gives_the_lower() -> None:
    days = [_day(f"2026-12-0{i}", 0.72) for i in range(1, 4)]  # 30 W
    out = estimate(days, [_period(10.8)], previous_w=11.0)
    assert out["method"] == "both" and out["estimated_w"] == pytest.approx(10.8)


def test_first_estimate_goes_in_step_by_step() -> None:
    """From 0 to 38 W: the first day at most 15 W, then halfway (and again at most +15 a day)."""
    days = [_day(f"2026-12-0{i}", 0.912) for i in range(1, 4)]  # 38 W
    first = estimate(days, today="2026-12-04")
    assert first["raw_w"] == pytest.approx(38.0) and first["estimated_w"] == pytest.approx(15.0)
    same_day = estimate(days, previous_w=15.0, previous_day="2026-12-04", today="2026-12-04")
    assert same_day["estimated_w"] == pytest.approx(15.0)  # a restart the same day does not step again
    second = estimate(days, previous_w=15.0, previous_day="2026-12-04", today="2026-12-05")
    assert second["estimated_w"] == pytest.approx(26.5)
