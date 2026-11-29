"""SPEC-meerdere-sets V16: own use of a set, standby against awake at 0 W."""

from __future__ import annotations

import pytest

from zephyr_core.self_use import Measurement, phase_watts, snapshot


def test_own_use_is_in_minus_out_per_hour() -> None:
    start = snapshot(0.0, {"dc_discharged": 1.0, "grid_input": 2.0, "dc_charged": 3.0, "output_home": 4.0}, 6.000)
    # One hour: 12 Wh from the battery, 3 Wh from the grid, 1 Wh out to the house.
    end = snapshot(3600.0, {"dc_discharged": 1.012, "grid_input": 2.003, "dc_charged": 3.0, "output_home": 4.001}, 5.988)
    got = phase_watts(start, end)
    assert got["counters_w"] == pytest.approx(14.0) and got["packs_w"] == pytest.approx(12.0) and got["hours"] == 1.0


def test_summary_gives_the_extra_of_staying_awake_and_only_counts_a_whole_run() -> None:
    m = Measurement(60, "2026-11-30T21:00:00+00:00")
    m.results["set1"] = {"standby": {"counters_w": 6.0, "packs_w": 5.5}, "awake": {"counters_w": 19.5, "packs_w": 19.0}}
    assert m.summary()["complete"] is False  # not finished
    m.finished = "2026-11-30T23:01:00+00:00"
    out = m.summary()
    assert out["complete"] and out["sets"]["set1"]["extra_awake_w"] == 13.5
    m.stopped = "solar"
    assert m.summary()["complete"] is False
