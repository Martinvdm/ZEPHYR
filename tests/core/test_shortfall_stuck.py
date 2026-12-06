"""A set stuck at a low power (OPDRACHT-set-hangt-tekort-en-herstart §2.1)."""

from __future__ import annotations

from zephyr_core.shortfall import Sample, ShortfallWatch

PACKS = (
    {"power_w": -207, "state": 2, "cell_max_v": 3.3, "soc": 97},
    {"power_w": 0, "state": 0, "cell_max_v": 3.48, "soc": 97},
)


def _s(t: float, w: float, limit: float, *, direction: int = -1, soc: float = 97.0) -> Sample:
    return Sample(
        at=t,
        wall=f"t{t:.0f}",
        direction=direction,
        limit_w=limit,
        measured_w=w,
        soc=soc,
        min_soc=10,
        max_soc=100,
        inv_temp_c=23.0,
        pack_temp_c=17.0,
        packs=PACKS,
    )


def _asked(t: float) -> float:
    """What the controller asks: it keeps raising, 700–1 400 W, a new value every 20 s."""
    return (700.0, 930.0, 1130.0, 1400.0, 960.0, 820.0)[int(t // 20) % 6]


def _run_6_12(watch: ShortfallWatch, until: float) -> tuple[float | None, float | None]:
    """Standby, then asked to deliver at 97 % (max 100); the set stays at 445 ± 1 W."""
    started = stuck = None
    for t in range(0, 120, 2):
        watch.update(_s(t, 0.0, 0.0, direction=0))
    for t in range(120, int(until), 2):
        cap = watch.cap()
        limit = _asked(t) if cap is None else min(_asked(t), cap[1])
        watch.update(_s(t, 445.0 + (t % 3) * 0.5, limit))
        if watch.started is not None:
            started = t
        if watch.became_stuck is not None:
            stuck = t
    return started, stuck


def test_delivering_at_a_full_battery_is_a_shortfall() -> None:
    watch = ShortfallWatch()
    started, _ = _run_6_12(watch, 400)
    assert started is not None and watch.period is not None


def test_a_flat_line_under_a_moving_limit_is_stuck() -> None:
    watch = ShortfallWatch()
    _, stuck = _run_6_12(watch, 120 + 600)
    p = watch.period
    assert p is not None and p.cause == "stuck"
    assert stuck is not None and stuck - 120 <= 360  # within ±5 min after the start of delivering
    assert p.asked_w == 1400.0
    assert p.from_standby
    assert p.packs_start[1]["state"] == 0 and p.packs_start[1]["cell_max_v"] == 3.48
    view = p.as_dict()
    assert view["cause"] == "stuck" and view["asked_w"] == 1400
    # The setpoint stops rising: what the set does plus 150 W.
    assert watch.cap() == (-1, p.cap_w)
    assert p.cap_w is not None and p.cap_w <= 445.0 + 150.0 + 1


def test_stuck_ends_when_the_set_follows_again() -> None:
    watch = ShortfallWatch()
    _run_6_12(watch, 720)
    for t in range(720, 800, 2):
        watch.update(_s(t, 890.0, 890.0))
    assert watch.period is None
    assert watch.periods[-1].cause == "stuck"


def test_charging_near_full_stays_an_exception() -> None:
    watch = ShortfallWatch()
    for t in range(0, 600, 2):
        watch.update(_s(t, 445.0, _asked(t), direction=1))
    assert watch.period is None and not watch.periods


def test_a_steady_shortfall_under_a_steady_limit_is_not_stuck() -> None:
    watch = ShortfallWatch()
    for t in range(0, 800, 2):
        watch.update(_s(t, 1700.0, 2400.0, soc=60.0))
    assert watch.period is not None and watch.period.cause == "unknown"
