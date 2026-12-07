"""Daily solar forecast next to the production counter."""

from __future__ import annotations

import datetime as dt

import pytest

from zephyr_core.solar_history import SolarHistory, energy_kwh, parse_detailed_forecast

TZ = dt.timezone(dt.timedelta(hours=1))


def _detail(day: str) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for half in range(48):
        start = dt.datetime.fromisoformat(f"{day}T00:00:00+01:00") + dt.timedelta(minutes=30 * half)
        kw = 1.0 if 20 <= half < 28 else 0.0  # 4 h at 1 kW = 4 kWh
        items.append(
            {
                "period_start": start if half % 2 else start.isoformat(),
                "pv_estimate": kw,
                "pv_estimate10": kw / 2,
                "pv_estimate90": kw * 1.5,
            }
        )
    return items


def test_parse_accepts_datetimes_and_strings_and_skips_junk() -> None:
    periods = parse_detailed_forecast([*_detail("2026-11-24"), {"pv_estimate": 1}, "x"])
    assert len(periods) == 48
    assert periods[1].start == "2026-11-24T00:30:00+01:00"
    assert parse_detailed_forecast(None) == [] and parse_detailed_forecast("abc") == []


def test_forecast_totals_and_hourly_production() -> None:
    h = SolarHistory()
    assert h.record_forecast("2026-11-24", "2026-11-23T23:00:30+01:00", "sensor.solcast", parse_detailed_forecast(_detail("2026-11-24")))
    f = h.days["2026-11-24"]["forecast"]
    assert (f["total_kwh"], f["total10_kwh"], f["total90_kwh"]) == (4.0, 2.0, 6.0)
    counter = 1000.0
    for hour in range(24):
        h.record_counter("2026-11-24", hour, counter)
        h.record_counter("2026-11-24", hour, counter + 5)  # a second reading in the same hour is ignored
        counter += 0.5 if 10 <= hour < 14 else 0.0
    h.record_counter("2026-11-25", 0, counter)
    assert h.production_per_hour("2026-11-24")[11] == 0.5
    row = h.summary()[0]
    assert row["actual_kwh"] == 2.0 and row["hours_measured"] == 24 and row["forecast_kwh"] == 4.0


def test_a_counter_that_starts_again_counts_from_0_and_old_days_are_pruned() -> None:
    h = SolarHistory()
    h.record_counter("2025-01-01", 0, 1.0)
    h.record_counter("2026-11-24", 5, 100.0)
    h.record_counter("2026-11-24", 6, 2.0)  # new meter: from 0
    h.record_counter("2026-11-24", 7, 2.5)
    h.record_counter("2026-11-24", 8, 9000.0)
    h.record_counter("2026-11-24", 9, 31.0)  # a total of counters, one started again: not 31 kWh of sun
    h.record_counter("2026-11-24", 10, 31.5)
    per_hour = h.production_per_hour("2026-11-24")
    assert per_hour[5] == 2.0 and per_hour[6] == 0.5 and per_hour[8] == 0.0 and per_hour[9] == 0.5
    assert "2025-01-01" not in h.days
    assert SolarHistory.from_dict(h.as_dict()).days == h.days


def test_energy_units() -> None:
    assert energy_kwh(1500, "Wh") == 1.5 and energy_kwh(2, "kWh") == 2 and energy_kwh(1, "W") is None


def test_missing_reading_is_spread_over_the_hours() -> None:
    """26-11: no reading in hour 1 (restart); the day total still counts."""
    h = SolarHistory()
    counter = 100.0
    for hour in range(24):
        if hour != 11:  # no reading in the middle of the day
            h.record_counter("2026-11-26", hour, counter)
        counter += 1.0 if 9 <= hour < 15 else 0.0
    h.record_counter("2026-11-27", 0, counter)
    hourly = h.production_per_hour("2026-11-26")
    assert len(hourly) == 24
    assert hourly[10] == hourly[11] == 1.0  # the 2 kWh from 10 to 12 o'clock, spread evenly
    assert h.summary()[0]["actual_kwh"] == 6.0


def test_energy_dashboard_forecast_in_kw() -> None:
    """Forecast.Solar and others give Wh per period (``wh_hours``); the planner takes kW."""
    from zephyr_core.solar_history import periods_from_wh_hours

    hourly = periods_from_wh_hours({"2026-11-28T12:00:00+00:00": 1500, "2026-11-28T11:00:00+00:00": 900})
    assert [(p.start[11:16], p.estimate, p.estimate10) for p in hourly] == [("11:00", 0.9, None), ("12:00", 1.5, None)]
    half = periods_from_wh_hours({"2026-11-28T11:00:00+00:00": 400, "2026-11-28T11:30:00+00:00": 600})
    assert [p.estimate for p in half] == [0.8, 1.2]
    assert periods_from_wh_hours({}) == []


# --- issue #394: Forecast.Solar via the Energy dashboard came out twice as high -----------------

FS_DAY = {  # Forecast.Solar style (UTC): sunrise 07:37, sunset 15:28; each value is the energy up to that time
    "2026-12-07T07:37:00+00:00": 0,
    "2026-12-07T08:00:00+00:00": 100,
    "2026-12-07T09:00:00+00:00": 500,
    "2026-12-07T10:00:00+00:00": 800,
    "2026-12-07T11:00:00+00:00": 900,
    "2026-12-07T12:00:00+00:00": 800,
    "2026-12-07T13:00:00+00:00": 500,
    "2026-12-07T14:00:00+00:00": 300,
    "2026-12-07T15:00:00+00:00": 100,
    "2026-12-07T15:28:00+00:00": 20,
}


def _kwh_planned(periods: list) -> float:
    from zephyr_core.forecast_plan import solar_per_quarter

    return sum(solar_per_quarter(periods).values())


def test_forecast_solar_with_sunrise_and_sunset_keeps_its_energy() -> None:
    from zephyr_core.solar_history import bin_wh_hours, periods_from_wh_hours

    binned = bin_wh_hours(FS_DAY, period_end=True)
    assert binned["2026-12-07T07:00:00+00:00"] == 100  # 07:37 (0) and up to 08:00 (100)
    assert binned["2026-12-07T10:00:00+00:00"] == 900  # the energy up to 11:00
    assert binned["2026-12-07T15:00:00+00:00"] == 20
    periods = periods_from_wh_hours(binned)
    assert {p.start[11:16]: round(p.estimate, 3) for p in periods}["10:00"] == 0.9  # kW per whole hour = Wh/1000
    assert _kwh_planned(periods) == pytest.approx(sum(FS_DAY.values()) / 1000)


def test_a_sunrise_on_the_half_hour_is_not_doubled() -> None:
    """Before: the smallest step (07:30 → 08:00) divided every hour by 0.5."""
    from zephyr_core.solar_history import periods_from_wh_hours

    raw = {"2026-12-07T07:30:00+00:00": 50, "2026-12-07T08:00:00+00:00": 400, "2026-12-07T09:00:00+00:00": 800}
    periods = periods_from_wh_hours(raw)
    assert [round(p.estimate, 3) for p in periods] == [0.1, 0.4, 0.8]
    assert _kwh_planned(periods) == pytest.approx(1.25)
    # Also unaligned (start keys as they come), each period over its own length.
    odd = periods_from_wh_hours({"2026-12-07T07:37:00+00:00": 46, **{k: v for k, v in raw.items() if k[11:13] != "07"}})
    assert _kwh_planned(odd) == pytest.approx(1.246)


def test_east_and_west_with_another_sunrise_add_up_per_hour() -> None:
    from zephyr_core.solar_history import bin_wh_hours, periods_from_wh_hours

    west = {
        "2026-12-07T07:52:00+00:00": 0,
        "2026-12-07T08:00:00+00:00": 20,
        "2026-12-07T09:00:00+00:00": 200,
        "2026-12-07T15:40:00+00:00": 60,
    }
    total: dict[str, float] = {}
    for series in (FS_DAY, west):
        for key, wh in bin_wh_hours(series, period_end=True).items():
            total[key] = total.get(key, 0.0) + wh
    assert total["2026-12-07T07:00:00+00:00"] == 120 and total["2026-12-07T08:00:00+00:00"] == 700
    periods = periods_from_wh_hours(total)
    assert _kwh_planned(periods) == pytest.approx((sum(FS_DAY.values()) + 280) / 1000)


def test_the_day_total_uses_each_period_length() -> None:
    from zephyr_core.solar_history import bin_wh_hours, periods_from_wh_hours

    h = SolarHistory()
    periods = periods_from_wh_hours(bin_wh_hours(FS_DAY, period_end=True))
    assert h.record_forecast("2026-12-07", "2026-12-06T23:00:30+01:00", "energy:forecast_solar", periods)
    assert h.days["2026-12-07"]["forecast"]["total_kwh"] == pytest.approx(4.02)
    assert h.days["2026-12-07"]["forecast"]["period_hours"] == 1.0


def test_a_counter_of_today_is_a_reset_and_a_one_off_0_a_glitch() -> None:
    """OPDRACHT-zonteller-dagreset: an inverter's counter of today goes 0.721 → 0.0 at 04:30 local and
    then rises from 0; a whole day of hours. A single 0 between two equal readings is left out."""
    h = SolarHistory()
    readings = {0: 0.721, 1: 0.721, 2: 0.721, 3: 0.721, 4: 0.721, 5: 0.0, 6: 0.0, 7: 0.0, 8: 0.05, 9: 0.12}
    for hour in range(10, 24):
        readings[hour] = 0.12 + (hour - 9) * 0.1
    for hour, value in readings.items():
        h.record_counter("2026-12-07", hour, value)
    h.record_counter("2026-12-08", 0, readings[23])
    per_hour = h.production_per_hour("2026-12-07")
    assert len(per_hour) == 24 and per_hour[4] == 0.0 and per_hour[7] == 0.05
    row = next(r for r in h.summary() if r["day"] == "2026-12-07")
    assert row["actual_kwh"] == pytest.approx(readings[23]) and row["hours_measured"] == 24

    g = SolarHistory()
    for hour, value in {9: 5.0, 10: 5.4, 11: 0.0, 12: 6.1, 13: 6.5}.items():
        g.record_counter("2026-12-07", hour, value)
    glitch = g.production_per_hour("2026-12-07")
    assert glitch[10] == 0.0 and glitch[11] == pytest.approx(0.7) and sum(glitch.values()) == pytest.approx(1.5)
