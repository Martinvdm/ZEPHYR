"""OPDRACHT-SPOED-live-800plus-starts §2: a dip in demand does not put the set to 0 W (standby) while the house keeps using power."""

from __future__ import annotations

from collections.abc import Callable

from conftest import load_fixture
from zephyr_core.engine import Mode, ReasonCode, SetView, StepResult, ZephyrEngine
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


def _run(house: Callable[[float], float], end: float, lag: int = 3) -> tuple[list[tuple[float, StepResult]], float]:
    """Every second: P1 = house + battery; the set does the setpoint of ``lag`` s ago. Returns (steps, Wh into the grid)."""
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), Mode.ZERO_METER)
    e.set_live(True, 0.0, [_view(0)])
    e.day_of = lambda _now: "2026-12-04"  # type: ignore[method-assign]
    history = [0] * (lag + 1)
    out: list[tuple[float, StepResult]] = []
    export = 0.0
    t = 0.0
    while t < end:
        power = history[-1 - lag]
        grid = house(t) + power
        export += max(-grid, 0.0) / 3600
        e.p1_reported(t, grid + (t % 2))
        r = e.step(t, [_view(power)], report_age=0.5)
        out.append((t, r))
        history.append(r.setpoint)
        t += 1.0
    return out, export


def _dips(t: float) -> float:
    """700 W base; from 120 s short loads of 800 W, 6 s on, 3 s off (like live 4-12, 19:00)."""
    if t < 120:
        return 700.0
    return 1500.0 if (t - 120) % 9 < 6 else 700.0


def test_the_set_stays_awake_while_the_house_uses_power() -> None:
    out, export = _run(_dips, 600, lag=2)
    after = [(t, r) for t, r in out if t > 60]
    assert all(r.setpoint <= -100 for _, r in after), [(t, r.setpoint, r.reason.code) for t, r in after if r.setpoint > -100][:5]
    # The lag of following a short load exports ~20 Wh in 10 min with or without this; staying
    # awake at 100 W while the house takes ≥ 700 W adds nothing to it.
    assert export < 25.0


def test_a_real_drop_still_goes_to_zero() -> None:
    """The house drops to 60 W: below min_power + 50, so idle (and no export)."""
    out, _ = _run(lambda t: 700.0 if t < 100 else 60.0, 300)
    last = out[-1][1]
    assert last.setpoint == 0 and last.reason.code is not ReasonCode.KEEP_AWAKE
