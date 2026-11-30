"""OPDRACHT-besparing-volledig: the whole cost log completed once, solar over every period."""

from __future__ import annotations

import datetime as dt
from datetime import UTC, timedelta
from typing import Any

import pytest

from zephyr_core.cost_complete import STATISTICS, complete_series
from zephyr_core.costs import Pools, QuarterInput, Summary, Tariffs, add_to_day, evaluate, quarter_status

T = Tariffs(energy_tax=0.09161, vat=21.0, markup_import=0.0165, markup_export=0.0165, solar_bonus=10.0)
Q = timedelta(minutes=15)
NL = dt.timezone(timedelta(hours=1))


def _old_records(first: dt.datetime, count: int, missing: set[int] = frozenset(), no_solar: set[int] = frozenset()) -> list[dict[str, Any]]:
    """Quarters as stored before 0.8.31: no pools, daylight, coverage or status."""
    out = []
    pools = Pools()
    for i in range(count):
        start = first + Q * i
        quarter = QuarterInput(
            start=start,
            minutes=15,
            import_kwh=0.10,
            export_kwh=0.02,
            charge_kwh=0.30 * 0.3 if i in missing else 0.30,  # measured over 30 % of the quarter
            discharge_kwh=0.05,
            solar_kwh=None if i in no_solar else 0.20,
            market=0.10,
            coverage=0.3 if i in missing else 1.0,
        )
        record = evaluate(quarter, T, pools, 30)
        for key in ("content",):
            record.pop(key, None)
        out.append(record)
    return out


def _complete(records: list[dict[str, Any]], **kw: Any):  # type: ignore[no-untyped-def]
    args = {
        "daylight_of": lambda moment: 7 <= moment.astimezone(NL).hour < 17,
        "capacity_kwh": 10.0,
        "solar": True,
        "statistics": {},
        "tariffs_for": lambda day: T,
        "days_in_month": lambda day: 30,
        "tz": NL,
    }
    args.update(kw)
    return complete_series(records, **args)


def test_old_log_without_inputs_gets_them_and_no_quarter_stays_without_data() -> None:
    # Like Bjorn's log from 25-11 22:30 up to 27-11: no pools/coverage, some incomplete quarters.
    records = _old_records(dt.datetime(2026, 11, 26, 9, 0, tzinfo=UTC), 12, missing={3, 4, 8})
    assert [quarter_status(r) for r in records].count("missing") == 3
    result = _complete(records)
    assert all(r["status"] in ("measured", "estimated") for r in records)
    assert result.still_missing == 0 and result.inputs == 12
    filled = records[3]
    # The old flag only says incomplete: half the quarter counts as measured, the rest is filled
    # at the neighbours' rate (0.09 + 0.5 × 0.30).
    assert filled["charge_kwh"] == pytest.approx(0.24, abs=0.01) and filled["status"] == "estimated"
    # The pools after the run equal a run with the same (completed) inputs from empty pools.
    pools = Pools()
    for r in records:
        evaluate(
            QuarterInput(
                start=dt.datetime.fromisoformat(r["start"]),
                minutes=15,
                import_kwh=r["import_kwh"],
                export_kwh=r["export_kwh"],
                charge_kwh=r["charge_kwh"],
                discharge_kwh=r["discharge_kwh"],
                solar_kwh=r["solar_kwh"],
                market=r["market"],
                coverage=r["coverage"],
                stored_kwh=r["stored_kwh"],
                daylight=r["daylight"],
            ),
            T,
            pools,
            30,
        )
    assert result.pools.as_dict() == pools.as_dict()


def test_battery_energy_from_the_statistics_of_the_battery_counters() -> None:
    # TOETS-besparing bevinding 1: 26-11 01:45–02:45 NL, charged 0.520/0.560/0.550/0.570 kWh.
    first = dt.datetime(2026, 11, 26, 0, 30, tzinfo=UTC)  # 01:30 NL
    records = _old_records(first, 6, missing={1, 2, 3, 4})
    stats = {(first + Q * (i + 1)).isoformat(): (kwh, 0.0) for i, kwh in enumerate((0.520, 0.560, 0.550, 0.570))}
    result = _complete(records, statistics=stats)
    assert [r["charge_kwh"] for r in records[1:5]] == [0.52, 0.56, 0.55, 0.57]
    assert all(r["fill"]["charge_kwh"] == STATISTICS and r["discharge_kwh"] == 0.0 for r in records[1:5])
    assert result.battery == {STATISTICS: 4}


def test_solar_filled_between_neighbours_by_day_and_0_at_night() -> None:
    day = _old_records(dt.datetime(2026, 11, 26, 10, 0, tzinfo=UTC), 5, no_solar={2})
    night = _old_records(dt.datetime(2026, 11, 26, 22, 0, tzinfo=UTC), 5, no_solar={2})
    _complete(day)
    _complete(night)
    assert day[2]["solar_kwh"] == pytest.approx(0.20) and day[2]["status"] == "estimated"
    assert night[2]["solar_kwh"] == 0.0
    assert day[2]["cost_no_solar"] is not None and day[2]["solar_direct_value"] is not None


def _month(no_solar: set[int]) -> Summary:
    records = _old_records(dt.datetime(2026, 11, 26, 10, 0, tzinfo=UTC), 8, no_solar=no_solar)
    totals: dict[str, float] = {}
    for r in records:
        add_to_day(totals, r)
    return Summary(days=1, totals=totals)


def test_one_quarter_without_solar_no_longer_hides_the_solar_of_a_period() -> None:
    partial = _month({3}).as_dict()
    assert partial["includes_solar"] is True and partial["solar_quarters_missing"] == 1
    assert partial["savings_solar"] is not None and partial["solar_export_value"] is not None
    complete = _month(set()).as_dict()
    assert complete["includes_solar"] is True and complete["solar_quarters_missing"] == 0


def test_solar_direct_plus_export_is_the_solar_saving() -> None:
    month = _month(set()).as_dict()
    assert month["solar_direct_value"] + month["solar_export_value"] == pytest.approx(month["savings_solar"], abs=0.01)


def test_grid_of_old_quarters_is_left_with_p1_counters() -> None:
    # OPDRACHT-oude-kwartieren-net: before 0.8.31 import and export came from the P1 counters and
    # were complete; only the battery was not (26-11 23:45 UTC: 0.702 kWh against 0.699 P1).
    counted = _old_records(dt.datetime(2026, 11, 26, 9, 0, tzinfo=UTC), 6, missing={2})
    _complete(counted, grid_counted=True)
    assert counted[2]["import_kwh"] == pytest.approx(0.10) and "import_kwh" not in counted[2]["fill"]
    assert counted[2]["charge_kwh"] > 0.30 * 0.3  # the battery is filled
    plain = _old_records(dt.datetime(2026, 11, 26, 9, 0, tzinfo=UTC), 6, missing={2})
    _complete(plain, grid_counted=False)
    assert plain[2]["import_kwh"] > 0.10 and "import_kwh" in plain[2]["fill"]  # without counters: as before


def test_battery_from_the_statistics_with_a_real_price_counts_as_measured() -> None:
    first = dt.datetime(2026, 11, 26, 0, 30, tzinfo=UTC)
    records = _old_records(first, 4, missing={1})
    stats = {(first + Q).isoformat(): (0.52, 0.0)}
    _complete(records, statistics=stats, grid_counted=True)
    assert records[1]["status"] == "measured" and records[1]["source"] == STATISTICS
    assert "estimated" not in records[1]
    day: dict[str, float] = {}
    for r in records:
        add_to_day(day, r)
    assert day.get("measured_statistics") == 1 and not day.get("estimated")


def test_undo_the_grid_fill_of_0_8_108() -> None:
    from zephyr_core.cost_complete import undo_grid_fill

    records = _old_records(dt.datetime(2026, 11, 26, 9, 0, tzinfo=UTC), 6, missing={2})
    _complete(records, grid_counted=False)  # as 0.8.108 did
    assert records[2]["import_kwh"] > 0.10
    live = {**records[3], "measured_share": 1.0, "fill": {"import_kwh": "interpolated"}, "fill_kwh": {"import_kwh": 0.05}}
    records[3] = live
    assert undo_grid_fill(records) == 1
    assert records[2]["import_kwh"] == pytest.approx(0.10) and "import_kwh" not in records[2]["fill"]
    assert records[3]["fill"] == {"import_kwh": "interpolated"}  # closed live: left alone


def _estimated_night(charge: float, added: float) -> list[dict[str, Any]]:
    """Night quarters already completed by 0.8.108: battery charge interpolated, no solar."""
    records = _old_records(dt.datetime(2026, 11, 26, 0, 0, tzinfo=UTC), 3)
    night = records[1]
    night.update(
        {
            "coverage": 1.0,
            "daylight": False,
            "import_kwh": 0.692,
            "export_kwh": 0.0,
            "charge_kwh": charge,
            "discharge_kwh": 0.0,
            "solar_kwh": 0.0,
            "status": "estimated",
            "fill": {"charge_kwh": "interpolated", "discharge_kwh": "interpolated"},
            "fill_kwh": {"charge_kwh": added},
        }
    )
    return records


def test_an_earlier_estimate_of_the_battery_is_replaced_by_the_statistics() -> None:
    # Bjorn 29-11: 26-11 01:15 charge 0,791 interpolated; the counters say 0,560.
    records = _estimated_night(0.7912, 0.40)
    result = _complete(records, statistics={records[1]["start"]: (0.560, 0.0)})
    night = records[1]
    assert night["charge_kwh"] == pytest.approx(0.560) and night["fill"]["charge_kwh"] == STATISTICS
    assert night["fill_kwh"]["charge_kwh"] == pytest.approx(0.560 - (0.7912 - 0.40), abs=1e-4)
    assert night["status"] == "measured" and night["source"] == STATISTICS
    assert night["house_kwh"] == pytest.approx(0.692 - 0.560, abs=1e-3)
    assert result.battery[STATISTICS] == 1


def test_an_estimate_never_makes_the_house_use_negative() -> None:
    records = _estimated_night(0.7912, 0.40)
    result = _complete(records)
    night = records[1]
    assert night["charge_kwh"] == pytest.approx(0.692) and night["house_kwh"] >= 0
    assert night["fill_kwh"]["charge_kwh"] == pytest.approx(0.40 - 0.0992, abs=1e-4)
    assert night["status"] == "estimated" and result.capped == 1


def test_measured_charge_is_never_cut() -> None:
    # The estimate added only 0,05; the rest was measured: cut by at most that, then discharge.
    records = _estimated_night(0.7912, 0.05)
    _complete(records)
    night = records[1]
    assert night["charge_kwh"] == pytest.approx(0.7412)
    assert night["discharge_kwh"] == pytest.approx(0.0492, abs=1e-4) and night["house_kwh"] >= -1e-4


def test_solar_at_night_is_0_and_no_estimate() -> None:
    # OPDRACHT-oude-kwartieren-net 3: 00:45 NL without a solar reading, battery and price real.
    records = _old_records(dt.datetime(2026, 11, 25, 23, 0, tzinfo=UTC), 3, no_solar={1})
    _complete(records)
    night = records[1]
    assert night["solar_kwh"] == 0.0 and night["fill"] == {"solar_ext_kwh": "night"}
    assert night["status"] == "measured" and "solar_counter" not in night.get("fill_causes", [])


def test_an_earlier_night_fill_no_longer_counts_as_estimated() -> None:
    # Filled by 0.8.108–0.8.114: interpolated 0 with status estimated; the battery from the statistics.
    records = _old_records(dt.datetime(2026, 11, 25, 23, 0, tzinfo=UTC), 3)
    night = records[1]
    night.update(
        {
            "coverage": 1.0,
            "daylight": False,
            "solar_kwh": 0.0,
            "status": "estimated",
            "fill": {"charge_kwh": "statistics", "solar_ext_kwh": "interpolated"},
            "fill_causes": ["solar_counter"],
        }
    )
    _complete(records)
    assert night["fill"] == {"charge_kwh": STATISTICS, "solar_ext_kwh": "night"}
    assert night["status"] == "measured" and night["source"] == STATISTICS and "fill_causes" not in night


def test_solar_by_day_without_reading_stays_an_estimate() -> None:
    records = _old_records(dt.datetime(2026, 11, 26, 11, 0, tzinfo=UTC), 3, no_solar={1})
    _complete(records)
    assert records[1]["fill"]["solar_ext_kwh"] == "interpolated" and records[1]["status"] == "estimated"


def test_a_stale_estimated_flag_does_not_keep_a_counted_night_quarter_estimated() -> None:
    # OPDRACHT-nacht-geschat: 25-11 23:45 UTC still estimated after 0.8.115; the stored
    # ``estimated: True`` (set from the old status) kept it so.
    records = _old_records(dt.datetime(2026, 11, 25, 23, 0, tzinfo=UTC), 3)
    night = records[1]
    night.update(
        {
            "coverage": 1.0,
            "daylight": False,
            "solar_kwh": 0.0,
            "status": "estimated",
            "estimated": True,
            "fill": {"charge_kwh": "statistics", "solar_ext_kwh": "night"},
        }
    )
    _complete(records)
    assert night["status"] == "measured" and "estimated" not in night and night["source"] == STATISTICS


def test_a_live_night_quarter_after_a_restart_is_measured() -> None:
    # 29-11 19:30 UTC: restart at night, the solar part filled with 0 ("interpolated", nothing added).
    records = _old_records(dt.datetime(2026, 11, 29, 19, 0, tzinfo=UTC), 3)
    night = records[1]
    night.update(
        {
            "coverage": 1.0,
            "daylight": False,
            "status": "estimated",
            "fill": {"solar_ext_kwh": "interpolated"},
            "fill_causes": ["solar_counter"],
        }
    )
    _complete(records)
    assert night["fill"] == {"solar_ext_kwh": "night"} and night["status"] == "measured" and "fill_causes" not in night


def test_csv_has_the_fill_and_its_causes() -> None:
    from zephyr_core.costs import to_csv

    rows = to_csv(
        [{"start": "x", "fill": {"solar_ext_kwh": "night", "charge_kwh": "statistics"}, "fill_causes": ["set"], "source": "statistics"}]
    )
    header, line = rows.splitlines()
    assert header.endswith(",source,fill,fill_causes,export_while_discharging_kwh,import_while_charging_kwh")
    assert line.endswith(",statistics,charge_kwh:statistics solar_ext_kwh:night,set,,")


def test_short_gap_with_statistics_is_measured() -> None:
    from zephyr_core.cost_complete import measured_from_counters

    record = {"status": "estimated", "fill": {"charge_kwh": "short_gap", "discharge_kwh": "statistics"}, "price_source": "nordpool"}
    assert measured_from_counters(record) == "measured"
