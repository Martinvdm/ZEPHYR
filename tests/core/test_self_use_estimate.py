"""OPDRACHT-herstart-standby §3: the set's own use."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from zephyr_core.cost_checks import energy_balance
from zephyr_core.planner import Action, Battery, Slot, step
from zephyr_core.self_use import Measurement, phase_watts, snapshot
from zephyr_core.self_use_estimate import estimate


def _day(day: str, raw: float, quarters: int = 96) -> dict:  # type: ignore[type-arg]
    return {"day": day, "difference_raw_kwh": raw, "quarters": quarters}


def test_seven_days_of_0_8_kwh_give_about_33_w() -> None:
    days = [_day(f"2026-11-{20 + i}", 0.8) for i in range(7)]
    days.insert(3, _day("2026-11-22b", 3.0))  # outside the band: does not count
    out = estimate(days, 7.68)
    assert out["estimated_w"] == pytest.approx(33.3, abs=0.1)
    assert out["days_used"] == 7
    assert [d["valid"] for d in out["days"]].count(False) == 1


def test_fewer_than_three_valid_days_no_estimate() -> None:
    assert estimate([_day("a", 0.8), _day("b", 0.8), _day("c", 0.8, quarters=60)], 7.68)["estimated_w"] is None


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
    assert after["difference_raw_kwh"] == before["difference_kwh"]


def test_measurement_of_only_zeros_is_not_valid() -> None:
    m = Measurement(60, "2026-11-29T10:00:00")
    zero = snapshot(0.0, {}, 5.0)
    end = snapshot(3600.0, {}, 5.0)
    m.results["a"] = {"standby": phase_watts(zero, end), "awake": phase_watts(zero, end)}
    m.finished = "2026-11-29T12:00:00"
    summary = m.summary()
    assert summary["complete"] is False and summary["reason"] == "no_data"
