"""Closed-loop backtest: the planner's plans carried out by the real engine (OPDRACHT-backtest-gesloten-lus)."""

from __future__ import annotations

import math
import sys
from datetime import datetime, timedelta

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import backtest_loop as bl
from backtest import TZ, Quarter, tariff_rules

from zephyr_core.planner import Battery, PlannerSettings
from zephyr_core.settings import Settings

START = datetime(2026, 6, 1, tzinfo=TZ)
BATTERY = Battery(9.38, 2.4, 2.4, 0.93, 0.93)
OFF = Settings(
    min_soc=10,
    max_soc=100,
    solar_start_power=0,
    solar_min_on=0,
    solar_stop_delay=0,
    min_power=0,
    reverse_min_power=0,
    target_grid_charge=0,
    target_grid_deliver=0,
    deadband=0,
    switch_delay=0,
).validated()


def _tariffs():  # type: ignore[no-untyped-def]
    return tariff_rules("zonneplan", START.date(), "2027")["2027 (no net metering)"]


def _day(load: float = 0.3, sun_peak: float = 0.35) -> list[Quarter]:
    """Cheap at night, expensive in the evening, solar around noon (no solar while grid charging)."""
    out = []
    for k in range(96):
        t = START + timedelta(minutes=15 * k)
        price = 0.40 if 17 <= t.hour <= 21 else (0.01 if 1 <= t.hour < 5 else 0.15)
        sun = sun_peak * max(0.0, math.sin((t.hour + t.minute / 60 - 6) / 14 * math.pi)) if 6 <= t.hour < 20 else 0.0
        out.append(Quarter(t, price, load, sun))
    return out


def test_without_thresholds_the_loop_matches_the_model() -> None:
    # Checks the simulator: same efficiency, controller thresholds off.
    run = bl.run_loop(_day(), _tariffs(), BATTERY, PlannerSettings(), OFF, sim_eta=0.93)
    assert abs(run.loop.grid_import - run.model.grid_import) <= 0.02 * run.model.grid_import
    assert abs(run.loop.total() - run.model.total()) <= 0.025 * abs(run.model.total())
    assert max(d.soc_gap for d in run.days.values()) < 2.0


def test_with_the_thresholds_a_cloudy_surplus_is_not_stored() -> None:
    # A small surplus (80-220 W, changing every minute) that the model stores and the loop does not
    # (start threshold 250 W over 30 s): finding #7 of the scan.
    quarters = [Quarter(q.start, 0.15, 0.1, 0.1 + 0.0375) for q in _day()[:48]]

    def solar_w(t: float) -> float:
        return 550.0 + 70.0 * math.sin(t / 60.0)  # house 400 W: surplus 80-220 W

    run = bl.run_loop(
        quarters, _tariffs(), BATTERY, PlannerSettings(), Settings(min_soc=10, max_soc=100).validated(), lambda t: 400.0, solar_w
    )
    assert run.loop.grid_export > run.model.grid_export + 0.5
    skipped = sum(d.solar_skipped for d in run.days.values())
    assert skipped > 0.5
    assert "geen `--history`" not in bl.report(run, "test")


def test_report_and_csv(tmp_path) -> None:  # type: ignore[no-untyped-def]
    quarters = _day()[:24]
    run = bl.run_loop(quarters, _tariffs(), BATTERY, PlannerSettings(), Settings(min_soc=10, max_soc=100).validated())
    text = bl.report(run, "2027")
    assert "| dag | kosten model | kosten lus |" in text and "kwartierwaarden" in text
    path = tmp_path / "q.csv"
    bl.write_csv(path, quarters, run)
    assert len(path.read_text().splitlines()) == len(quarters) + 1
