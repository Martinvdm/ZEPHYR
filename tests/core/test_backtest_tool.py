"""The backtest tool runs on small synthetic files (format of the private data)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import backtest


def _files(tmp: Path) -> tuple[Path, Path, Path]:
    start = datetime(2026, 6, 1, tzinfo=UTC)
    prices, p1, solar = tmp / "prices.csv", tmp / "p1.csv", tmp / "solar.csv"
    with prices.open("w") as fh:
        fh.write("datum_nl;datum_utc;prijs_excl_belastingen\n")
        for k in range(3 * 96):
            t = start + timedelta(minutes=15 * k)
            price = 0.30 if 17 <= t.hour <= 20 else (-0.02 if 10 <= t.hour <= 13 else 0.08)
            decimal_comma = f"{price:.6f}".replace(".", ",")
            fh.write(f'"{t:%Y-%m-%d %H:%M:%S}";"{t:%Y-%m-%d %H:%M:%S}";{decimal_comma}\n')
    with p1.open("w") as fh:
        fh.write("uur_utc,afname_kwh,teruglevering_kwh\n")
        for h in range(72):
            t = start + timedelta(hours=h)
            sun = 2.0 if 8 <= t.hour <= 15 else 0.0
            fh.write(f"{t:%Y-%m-%dT%H:%MZ},{0.0 if sun else 0.5:.3f},{max(sun - 0.5, 0):.3f}\n")
    with solar.open("w") as fh:
        fh.write("entity_id,state,last_changed\n")
        total = 1000.0
        for h in range(73):
            t = start + timedelta(hours=h)
            fh.write(f"sensor.pv,{total:.3f},{t:%Y-%m-%dT%H:%M:%S.000Z}\n")
            total += 2.0 if 8 <= t.hour <= 15 else 0.0
    return prices, p1, solar


def test_backtest_runs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    prices, p1, solar = _files(tmp_path)
    backtest.main(["--prices", str(prices), "--p1", str(p1), "--solar", str(solar), "--capacity", "5"])
    out = capsys.readouterr().out
    assert "planner" in out and "2027" in out
    quarters = backtest.build_quarters(prices, p1, solar, None)
    assert len(quarters) == 71 * 4
    assert sum(q.solar for q in quarters) == pytest.approx(2.0 * 8 * 3 - 2.0, abs=2.1)


def test_backtest_loop_runs_on_the_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The closed loop (OPDRACHT-backtest-gesloten-lus) on the same files, with second data from a history CSV."""
    import backtest_loop

    prices, p1, solar = _files(tmp_path)
    history = tmp_path / "history.csv"
    start = datetime(2026, 6, 1, tzinfo=UTC)
    with history.open("w") as fh:
        fh.write("entity_id,state,last_changed\n")
        for m in range(0, 26 * 60, 5):
            t = start + timedelta(minutes=m)
            sun = 2000.0 if 8 <= t.hour <= 15 else 0.0
            fh.write(f"sensor.p1,{500.0 - sun:.1f},{t:%Y-%m-%dT%H:%M:%S.000Z}\n")
    files = ["--prices", str(prices), "--p1", str(p1), "--solar", str(solar), "--capacity", "5", "--rules", "2027"]
    loop = ["--days", "1", "--history", str(history), "--p1-entity", "sensor.p1", "--csv", str(tmp_path / "q.csv")]
    backtest_loop.main([*files, *loop])
    out = capsys.readouterr().out
    assert "kosten lus" in out and "kwartierwaarden" not in out
    assert (tmp_path / "q-2027.csv").exists()


def test_backtest_loop_from_history_only(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Quarters from the second data itself (no hourly files): house = P1 + solar − battery, start SOC from the history."""
    import backtest_loop

    prices, _, _ = _files(tmp_path)
    history = tmp_path / "history.csv"
    start = datetime(2026, 6, 1, tzinfo=UTC)
    with history.open("w") as fh:
        fh.write("entity_id,state,last_changed\n")
        fh.write(f"sensor.soc,30,{start:%Y-%m-%dT%H:%M:%S.000Z}\n")
        for m in range(0, 26 * 60, 5):
            t = start + timedelta(minutes=m)
            sun = 2000.0 if 8 <= t.hour <= 15 else 0.0
            stamp = f"{t:%Y-%m-%dT%H:%M:%S.000Z}"
            fh.write(f"sensor.p1,{500.0 - sun:.1f},{stamp}\nsensor.pv,{sun:.1f},{stamp}\nsensor.bat,0,{stamp}\n")
            if m == 600:
                fh.write(f"sensor.pv,unavailable,{stamp}\n")  # skipped: the last value holds
    args = ["--prices", str(prices), "--history", str(history), "--p1-entity", "sensor.p1", "--solar-entity", "sensor.pv"]
    backtest_loop.main([*args, "--battery-entity", "sensor.bat", "--soc-entity", "sensor.soc", "--rules", "2027", "--days", "1"])
    out = capsys.readouterr().out
    assert "kosten lus" in out and "+ 1.0 d" in out


def test_quarters_from_history_integrates_the_step_functions() -> None:
    import backtest_loop

    t0 = datetime(2026, 6, 1, tzinfo=UTC)
    prices = {t0 + timedelta(minutes=15 * k): 0.1 for k in range(4)}
    quarters = backtest_loop.quarters_from_history(
        prices, t0, t0 + timedelta(hours=2), lambda t: 400.0, lambda t: 1200.0 if t < 1800 else 0.0
    )
    assert len(quarters) == 4  # stops where the prices stop
    assert quarters[0].load == pytest.approx(0.1) and quarters[0].solar == pytest.approx(0.3) and quarters[2].solar == 0.0
