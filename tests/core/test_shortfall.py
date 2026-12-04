"""OPDRACHT-set-vermogen-temperatuur: a set that does less than its own limit."""

from __future__ import annotations

from itertools import pairwise

import pytest

from zephyr_core.shortfall import Sample, ShortfallWatch


def _s(t: float, w: float, *, direction: int = -1, limit: float = 2400.0, soc: float = 50.0, inv: float | None = 20.0) -> Sample:
    return Sample(
        at=t, wall=f"t{t:.0f}", direction=direction, limit_w=limit, measured_w=w, soc=soc, min_soc=10, max_soc=100, inv_temp_c=inv
    )


def test_delivering_less_than_the_limit_starts_after_a_minute_with_heat() -> None:
    watch = ShortfallWatch()
    for t in range(0, 100, 2):
        watch.update(_s(t, 2400.0))  # the block starts at 20 °C
    for t in range(100, 300, 2):
        w = 2400.0 - (t - 100) * 1.5  # down to ±2 100 W in 3 min
        watch.update(_s(t, w, inv=33.0))
        if watch.started is not None:
            started_at = t
    assert watch.period is not None
    assert 230 <= started_at <= 250  # short from t≈182 (gap 120 W), +60 s
    assert watch.period.cause == "heat"  # 13 °C above the start of the block
    direction, cap = watch.cap()  # type: ignore[misc]
    assert direction == -1 and cap < 2400.0


def test_below_20_percent_the_cause_is_low_soc() -> None:
    watch = ShortfallWatch()
    for t in range(0, 200, 2):
        watch.update(_s(t, 2400.0 if t < 40 else 1900.0, soc=15.0))
    assert watch.period is not None and watch.period.cause == "low_soc"


def test_charging_above_90_percent_is_no_shortfall() -> None:
    watch = ShortfallWatch()
    for t in range(0, 300, 2):
        watch.update(_s(t, 2400.0 if t < 40 else 2000.0, direction=1, soc=95.0))
    assert watch.period is None and not watch.periods


def test_ramping_after_a_limit_change_is_no_shortfall() -> None:
    watch = ShortfallWatch()
    for t in range(0, 25, 1):
        watch.update(_s(t, t * 90.0))  # the set starts: 0 → 2 250 W in 25 s
    for t in range(25, 120, 2):
        watch.update(_s(t, 2400.0))
    assert watch.period is None and not watch.periods


def test_the_period_ends_when_the_set_does_what_it_is_asked() -> None:
    watch = ShortfallWatch()
    for t in range(0, 200, 2):
        watch.update(_s(t, 2400.0 if t < 40 else 1900.0))
    assert watch.period is not None
    for t in range(200, 260, 2):
        watch.update(_s(t, 2400.0))  # cooled down
    assert watch.period is None and len(watch.periods) == 1
    assert watch.view(260.0)["periods"][0]["mean_w"] < 2100


TABLE = [  # 3-12, the third export block (UTC → seconds from 16:16), W, SOC
    (0, 2400, 48),
    (180, 2278, 47),
    (480, 2190, 46),
    (840, 2103, 43),
    (1200, 2014, 41),
    (1740, 1926, 38),
    (4500, 1907, 26),
    (4560, 1823, 25),
    (5280, 1731, 22),
    (6360, 1722, 17),
]


def _interp(t: float) -> tuple[float, float]:
    for (t0, w0, s0), (t1, w1, s1) in pairwise(TABLE):
        if t0 <= t <= t1:
            f = (t - t0) / (t1 - t0)
            return w0 + f * (w1 - w0), s0 + f * (s1 - s0)
    return float(TABLE[-1][1]), float(TABLE[-1][2])


def test_backtest_on_the_history_of_3_12() -> None:
    """One period from ±16:19 to the end of the block (18:02), on average ±1.95 kW."""
    watch = ShortfallWatch()
    for t in range(0, 6361, 30):
        w, soc = _interp(t)
        watch.update(_s(t, w, soc=soc, inv=None))
    watch.update(_s(6400, 0.0, direction=0, limit=0.0, soc=17.0, inv=None))  # the block ends
    assert len(watch.periods) == 1
    p = watch.periods[0].as_dict()
    assert 120 <= watch.periods[0].start_at <= 420
    assert p["mean_w"] == pytest.approx(1950, abs=80)


def test_the_periods_survive_a_restart() -> None:
    """Diagnose 4-12: two heat periods in the night were gone after a restart (§2.4 needs three)."""
    watch = ShortfallWatch()
    for t in range(0, 100, 2):
        watch.update(_s(t, 2400.0))
    for t in range(100, 400, 2):
        watch.update(_s(t, 2000.0, inv=50.0))
    for t in range(400, 500, 2):
        watch.update(_s(t, 2400.0, inv=50.0))  # ended: does what it is asked again
    for t in range(500, 700, 2):
        watch.update(_s(t, 1900.0, inv=52.0))  # a second one, still running at the stop
    assert len(watch.periods) == 1 and watch.period is not None
    # Stop at monotonic 700 (wall 10 000), start again at monotonic 5 (wall 10 600).
    stored = watch.export(700.0, 10_000.0)
    again = ShortfallWatch()
    again.restore(stored, 5.0, 10_600.0)
    assert len(again.periods) == 2 and again.period is None
    first, second = again.periods
    assert first.as_dict() == watch.periods[0].as_dict()
    assert second.end is not None and second.cause == "heat" and second.as_dict()["mean_w"] == 1900
    assert first.end_at is not None and abs(first.end_at - (5.0 - 600.0 - (700.0 - watch.periods[0].end_at))) < 0.2
    assert again.count_24h(5.0) == 2
    assert again.count_24h(5.0 + 86_400.0) == 0
    again.restore([{"direction": "x"}, "nonsense"], 5.0, 10_600.0)  # bad items are skipped
    assert len(again.periods) == 2
