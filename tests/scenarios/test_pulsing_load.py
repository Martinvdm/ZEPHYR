"""OPDRACHT-accu-naar-net §3.3/§A.3: a pulsing load is not followed; the battery holds the base load."""

from __future__ import annotations

from collections.abc import Callable

from conftest import load_fixture
from zephyr_core.engine import Mode, ReasonCode, SetView, StepResult, ZephyrEngine
from zephyr_core.pulsing import PulseDetector
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report


def _view(power: int) -> SetView:
    data = load_fixture("deliver_760")
    charge, deliver = max(power, 0), max(-power, 0)
    data["properties"].update(
        electricLevel=60,
        outputPackPower=charge,
        packInputPower=deliver,
        gridInputPower=charge,
        outputHomePower=deliver,
        inputLimit=charge,
        outputLimit=deliver,
    )
    return SetView("a", 1, parse_report(data), True, capacity_kwh=11.0)


def _oven(t: float, start: float = 120.0, pulses: int = 12, on: int = 23, off: int = 27) -> float:
    if t < start or t >= start + pulses * (on + off):
        return 220.0
    return 2065.0 if (t - start) % (on + off) >= off else 220.0


def _run(house: Callable[[float], float], end: float, detect: bool = True) -> tuple[list[tuple[float, StepResult]], list[float]]:
    """Every second: P1 = house + battery, the set does the last setpoint. Returns (steps, Wh from the battery into the grid)."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), Mode.ZERO_METER)
    if not detect:
        e.pulsing.update = lambda *_a, **_k: False  # type: ignore[method-assign]
    e.set_live(True, 0.0, [_view(0)])
    e.day_of = lambda _now: "2026-12-04"
    power, out, export = 0, [], []
    t = 0.0
    while t < end:
        grid = house(t) + power
        export.append(min(max(-grid, 0.0), max(-power, 0)) / 3600)
        e.p1_reported(t, grid + (t % 2))  # a watt up and down: the meter interval is known
        r = e.step(t, [_view(power)], report_age=0.5)
        out.append((t, r))
        power = r.setpoint
        t += 1.0
    return out, export


def test_pulsing_oven_holds_the_base_load() -> None:
    out, _export = _run(_oven, 120 + 12 * 50 + 300)
    pulsing = [(t, r) for t, r in out if r.reason.code is ReasonCode.PULSING_LOAD]
    assert pulsing, "pattern not recognised"
    first = pulsing[0][0]
    assert first <= 120 + 3 * 50 + 5  # after at most 3 pulses
    held = {r.setpoint for t, r in pulsing}
    assert all(-260 <= sp <= -180 for sp in held)  # ≈ the base load
    assert pulsing[0][1].reason.params["period"] == 50
    # From the battery into the grid while the pattern runs: ≈ nothing.
    during = [r for t, r in out if first + 1 < t < pulsing[-1][0]]
    assert all(r.reason.code is ReasonCode.PULSING_LOAD for r in during)
    # After 2 periods without a pulse: following again.
    end_pulses = 120 + 12 * 50
    last = pulsing[-1][0]
    assert end_pulses < last <= end_pulses + 2 * 50 + 30
    assert out[-1][1].reason.code is not ReasonCode.PULSING_LOAD


def test_less_battery_into_the_grid_than_following() -> None:
    """§A.3 toets: in the pulse period < 10 % of what following sends into the grid."""
    out, held = _run(_oven, 120 + 12 * 50)
    _, followed = _run(_oven, 120 + 12 * 50, detect=False)
    first = next(i for i, (_, r) in enumerate(out) if r.reason.code is ReasonCode.PULSING_LOAD)
    assert sum(followed[first:]) > 1.0
    assert sum(held[first:]) < 0.1 * sum(followed[first:])


def test_a_kettle_is_followed() -> None:
    out, _ = _run(lambda t: 2220.0 if 60 <= t < 240 else 220.0, 400)
    assert all(r.reason.code is not ReasonCode.PULSING_LOAD for _, r in out)


def test_mixed_pulses_are_no_pattern() -> None:
    d = PulseDetector(800)
    t = 0
    for i in range(12):
        for _ in range(27):
            assert not d.update(t, 220.0, "d")
            t += 1
        for _ in range(23):
            assert not d.update(t, 2065.0 if i % 2 else 720.0, "d")
            t += 1


def test_the_day_tally() -> None:
    d = PulseDetector(800)
    t = 0
    for _ in range(8):
        for level, n in ((220.0, 27), (2065.0, 23)):
            for _ in range(n):
                d.update(t, level, "2026-12-04")
                t += 1
    view = d.view(t)
    assert view["active"] and view["base_w"] == 220 and view["high_w"] == 2065 and view["period_s"] == 50
    assert view["days"] == [{"day": "2026-12-04", "episodes": 1, "minutes": round((t - 1 - 150) / 60, 1)}]
    for _ in range(120):
        d.update(t, 220.0, "2026-12-04")
        t += 1
    assert not d.active and d.released == "quiet"


def test_the_day_counts_the_avoided_export() -> None:
    """§A.3: per day, battery into the grid during the episodes, current control against ZEPHYR (shadow)."""
    d = PulseDetector(800)
    t = 0
    for _ in range(8):
        for level, n in ((220.0, 27), (2065.0, 23)):
            for _ in range(n):
                d.update(t, level, "2026-12-04")
                d.count_export(1.0, 900.0 if level < 1000 else 0.0, 0.0)
                t += 1
    day = d.view(t)["days"][0]
    assert day["export_zephyr_kwh"] == 0.0 and day["export_current_kwh"] > 0
    assert day["avoided_kwh"] == day["export_current_kwh"]
