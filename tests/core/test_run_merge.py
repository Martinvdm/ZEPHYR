"""OPDRACHT-herstart-standby §4: overlapping appliance runs become one."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from zephyr_core.appliances import Run, detect_runs, merge_runs

T0 = datetime(2026, 12, 1, 0, 35, tzinfo=UTC)


def _run(start: datetime, minutes: int, watts: float) -> Run:
    return Run(start, minutes, watts * minutes / 60_000, tuple([watts] * minutes))


def test_run_inside_another_merges_with_the_energy_of_the_first() -> None:
    a = _run(T0, 131, 557)  # 00:35–02:46, ~1.216 kWh
    b = _run(T0 + timedelta(minutes=37), 94, 463)  # 01:12–02:46
    out = merge_runs([a, b], "dishwasher")
    assert len(out) == 1
    assert out[0].start == T0 and out[0].minutes == 131 and out[0].merged == 1
    assert out[0].kwh == pytest.approx(a.kwh)


def test_seven_washer_runs_of_one_wash_become_one() -> None:
    start = datetime(2026, 11, 19, 13, 28, 33, tzinfo=UTC)
    runs = [_run(start + timedelta(seconds=57 * i), 45 + i, 170) for i in range(7)]
    out = merge_runs(runs, "washer")
    assert len(out) == 1 and out[0].merged == 6 and out[0].start == start


def test_separate_runs_stay_apart() -> None:
    a = _run(T0, 60, 1000)
    b = _run(T0 + timedelta(minutes=90), 60, 1000)
    assert merge_runs([b, a]) == [a, b]


def _wash(day: datetime) -> list[tuple[datetime, float]]:
    return [(day, 2200.0), (day + timedelta(minutes=10), 300.0), (day + timedelta(minutes=70), 0.0)]


def test_same_history_read_twice_from_another_start_gives_one_run() -> None:
    day = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
    samples = [(day - timedelta(hours=2), 0.0), *_wash(day), (day + timedelta(hours=3), 0.0)]
    first = detect_runs(samples, window_start=day - timedelta(hours=2))
    # A second reading whose window begins inside the run: that part is not a run of its own.
    later = [(day + timedelta(minutes=20), 300.0), (day + timedelta(minutes=70), 0.0), (day + timedelta(hours=3), 0.0)]
    second = detect_runs(later, window_start=day + timedelta(minutes=20))
    assert second == []
    assert len(merge_runs(first + second)) == 1
