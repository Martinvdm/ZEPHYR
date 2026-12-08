"""OPDRACHT-verbruikers-temperatuur: use against the outdoor temperature."""

from __future__ import annotations

import random

import pytest

from zephyr_core.degree_days import daily_degree_days, degree_days, effective, fit, spread_over_hours


def test_effective_temperature_looks_back_24_hours() -> None:
    hourly = [10.0] * 24 + [0.0]
    t = effective(hourly)
    assert t[0] == 10.0 and t[23] == 10.0
    assert t[24] == pytest.approx(0.7 * 0.0 + 0.3 * 10.0)


def test_degree_days_around_the_heating_limit() -> None:
    assert degree_days([16.0] * 24) == 0.0
    assert degree_days([20.0] * 24) == 0.0  # above the limit: only standby use
    assert degree_days([6.0] * 24) == pytest.approx(10.0)
    assert degree_days([6.0] * 12 + [26.0] * 12) == pytest.approx(5.0)
    assert degree_days([6.0] * 10) is None  # too few hours


def test_daily_degree_days_carry_the_day_before() -> None:
    days = {"2026-12-01": [16.0] * 24, "2026-12-02": [6.0] * 24}
    out = daily_degree_days(days)
    assert out["2026-12-01"] == 0.0
    # The first hours of the 2nd still remember the mild day before: a little less than 10.
    assert 8.0 < out["2026-12-02"] < 10.0


def _days(a: float, b: float, n: int, noise: float = 0.3, seed: int = 1) -> dict[str, tuple[float, float]]:
    rng = random.Random(seed)
    out = {}
    for i in range(n):
        dd = 2.0 + (i * 7 % 11)  # 2–12 degree days
        out[f"2026-11-{i + 1:02d}"] = (dd, a * dd + b + rng.uniform(-noise, noise))
    return out


def test_fit_finds_known_a_and_b() -> None:
    f = fit(_days(1.5, 2.0, 20))
    assert f.active and f.reason is None
    assert f.kwh_per_degree_day == pytest.approx(1.5, abs=0.1)
    assert f.standby_kwh == pytest.approx(2.0, abs=0.5)
    assert f.forecast(8.0) == pytest.approx(14.0, abs=0.6)


def test_an_outlier_is_removed() -> None:
    days = _days(1.5, 2.0, 20)
    days["2026-11-05"] = (days["2026-11-05"][0], 60.0)  # a day with a meter error
    f = fit(days)
    assert "2026-11-05" in f.removed
    assert f.kwh_per_degree_day == pytest.approx(1.5, abs=0.15)


def test_too_few_cold_days_is_not_active() -> None:
    f = fit(_days(1.5, 2.0, 8))
    assert not f.active and f.reason == "too_few_cold_days"
    mild = {f"2026-10-{i + 1:02d}": (0.5, 2.0) for i in range(20)}
    assert fit(mild).reason == "too_few_cold_days"


def test_standby_is_never_negative() -> None:
    f = fit({f"2026-11-{i + 1:02d}": (2.0 + i % 10, 1.5 * (2.0 + i % 10) - 3.0) for i in range(20)})
    assert f.standby_kwh == 0.0 and f.kwh_per_degree_day > 0


def test_spread_over_the_own_hourly_profile() -> None:
    shape = [0.0] * 6 + [2.0] * 3 + [1.0] * 15
    out = spread_over_hours(12.0, shape)
    assert sum(out) == pytest.approx(12.0)
    assert out[0] == 0.0 and out[6] == pytest.approx(2 * out[10])
    assert sum(spread_over_hours(24.0, [0.0] * 24)) == pytest.approx(24.0)


def test_the_correction_is_against_the_mean_of_the_last_14_days() -> None:
    from zephyr_core.degree_days import baseline_kwh, day_correction

    days = {f"2026-11-{i + 1:02d}": (8.0, 14.0) for i in range(20)}  # 8 dd, 14 kWh a day
    fit_info = {"active": True, "kwh_per_degree_day": 1.5, "standby_kwh": 2.0}
    assert day_correction(fit_info, days, 12.0) == pytest.approx(6.0)  # 4 dd colder: +6 kWh
    assert day_correction(fit_info, days, 2.0) == pytest.approx(-9.0)
    assert day_correction(fit_info, days, -40.0) == pytest.approx(-14.0)  # never below no use
    assert day_correction(fit_info, days, 60.0) == pytest.approx(28.0)  # at most twice the mean day
    assert day_correction({"active": False}, days, 12.0) is None
    assert baseline_kwh(days) == pytest.approx(14.0)


# --- OPDRACHT-airco-koelgrens: heating and cooling apart ----------------------------------------


def test_cooling_degree_days_mirror_the_heating_ones() -> None:
    from zephyr_core.degree_days import degree_days

    hot = [26.0] * 24
    assert degree_days(hot, 22.0, cooling=True) == 4.0
    assert degree_days(hot, 16.0) == 0.0
    cold = [10.0] * 24
    assert degree_days(cold, 22.0, cooling=True) == 0.0 and degree_days(cold, 16.0) == 6.0


def test_a_mixed_day_is_split_per_hour() -> None:
    from zephyr_core.degree_days import split_day

    hours = [(0.5, "heat")] * 6 + [(0.1, "other")] * 6 + [(0.8, "cool")] * 6 + [(0.1, None)] * 6
    parts = split_day(hours, dd=1.0, cdd=2.0, cooling=True)
    assert parts["heat"] == (3.0, 6)
    # The cooling hours, plus the standby hours (other, unknown) to the day's mode (more cooling).
    assert parts["cool"] == (pytest.approx(4.8 + 1.2), 6)
    # Without cooling all goes to heating.
    assert set(split_day(hours, 1.0, 2.0, cooling=False)) == {"heat"}


def test_a_summer_of_mild_days_keeps_the_winter() -> None:
    from zephyr_core.degree_days import KEEP_MILD_DAYS, fit, keep_newest

    winter = {f"2026-01-{d:02d}": [float(d % 10 + 2), 1.5 * (d % 10 + 2) + 2.0] for d in range(1, 31)}
    summer = {f"2026-07-{d:02d}": [0.0, 2.0] for d in range(1, 31)} | {f"2026-08-{d:02d}": [0.0, 2.0] for d in range(1, 31)}
    kept = keep_newest({**winter, **summer})
    assert all(d in kept for d in winter) and sum(1 for d in kept if d >= "2026-07") == KEEP_MILD_DAYS
    result = fit({d: (v[0], v[1]) for d, v in kept.items()}, window=len(kept))
    assert result.active and abs(result.kwh_per_degree_day - 1.5) < 0.05


def test_the_correction_adds_heating_and_cooling() -> None:
    from zephyr_core.degree_days import modes_correction

    heat = {"active": True, "kwh_per_degree_day": 1.0}
    cool = {"active": True, "kwh_per_degree_day": 0.5}
    out = modes_correction([(heat, 2.0, 4.0), (cool, 1.0, 5.0)], mean_kwh=10.0)
    assert out == {"0": pytest.approx(2.0), "1": pytest.approx(2.0)}
    assert modes_correction([({"active": False}, 0.0, 1.0)], 5.0) is None
    # Bounded at twice the mean day.
    big = modes_correction([(heat, 0.0, 100.0)], mean_kwh=3.0)
    assert big == {"0": pytest.approx(6.0)}
