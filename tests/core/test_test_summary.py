"""Write-test summary and idle-small counter (MEET-W9)."""

from __future__ import annotations

from zephyr_core.test_summary import IdleSmall, summarize


def _report(t: float, home: float, dc: float, p1: float, grid_in: float = 0.0) -> dict[str, object]:
    return {"t": t, "set": 1, "home": home, "grid_in": grid_in, "dc": dc, "p1": p1, "smartMode": 1, "acMode": 2}


def test_delivering_75_w() -> None:
    reports = [_report(2, 0, 0, 150), _report(4, 40, -50, 110)] + [_report(t, 75 + (t % 4 - 1), -90, 75) for t in range(6, 62, 2)]
    s = summarize({"power": -75, "duration": 60, "p1_before": 150, "reports": reports})
    assert s["ac_w"] == 75.0 or abs(s["ac_w"] - 75) < 1.5
    assert abs(s["deviation_w"]) < 1.5 and s["stdev_w"] < 2
    assert s["dc_w"] == 90.0 and abs(s["efficiency"] - 75 / 90) < 0.02  # AC ÷ DC
    assert s["within_10w_s"] == 6.0
    assert s["p1_before_w"] == 150 and s["p1_w"] == 75


def test_charging_uses_grid_input_and_dc_over_ac() -> None:
    reports = [_report(t, 0, 45, -50, grid_in=50) for t in range(2, 62, 2)]
    s = summarize({"power": 50, "duration": 60, "reports": reports})
    assert s["ac_w"] == 50.0 and abs(s["efficiency"] - 0.9) < 1e-6


def test_a_set_that_stays_at_zero() -> None:
    s = summarize({"power": -30, "duration": 60, "reports": [_report(t, 0, 0, 200) for t in range(2, 62, 2)]})
    assert s["ac_w"] == 0.0 and s["within_10w_s"] is None and s["efficiency"] is None


def test_idle_small_over_24_hours() -> None:
    idle = IdleSmall()
    t = 0.0
    for _ in range(60):  # 10 min idle at 80 W import, steps of 10 s
        idle.add(t, True, 80.0)
        t += 10
    idle.add(t, False, 300.0)
    v = idle.view(t)
    assert v["times"] == 1 and v["seconds"] == 590 and abs(v["kwh"] - 80 * 590 / 3600 / 1000) < 1e-3
    assert idle.view(t + 25 * 3600) == {"seconds": 0, "kwh": 0.0, "times": 0}  # out of the window
