"""OPDRACHT-afknijpen-meerdere-omvormers: the largest limits, the smallest go off."""

from __future__ import annotations

from zephyr_core.curtail_inverters import (
    BACK_ON_S,
    ESCALATE_S,
    MIN_SWITCH_S,
    Inverter,
    Shedder,
    from_legacy,
    inverters_from_options,
    regulator_percent,
    roles,
)

BIG = Inverter("a", "Dak", "limit", "number.a", 3000.0)
SMALL = Inverter("b", "Schuur", "limit", "number.b", 2000.0)
MICRO = Inverter("c", "Micro", "switch", "switch.c", 800.0)
EXPORT = Inverter("d", "", "export_limit", "switch.d")


def test_the_largest_limit_regulates_and_the_smallest_go_first() -> None:
    regulator, units, export = roles([SMALL, MICRO, BIG, EXPORT])
    assert regulator is BIG and [u.id for u in units] == ["c", "b"] and export == [EXPORT]


def test_the_regulator_follows_the_grid() -> None:
    # 3 kW limit inverter giving 3000 W, 1500 W export, no room: 1450 W = 48 %.
    assert regulator_percent(3000, -1500, 0, 3000) == 48
    # 4000 W export: it alone cannot stop it (0 %).
    assert regulator_percent(3000, -4000, 0, 3000) == 0
    assert regulator_percent(3000, -1500, 2000, 3000) == 100  # the batteries take it first


def _run(
    shedder: Shedder,
    start: float,
    seconds: float,
    grid: float,
    percent: float | None,
    units: list[Inverter],
    has_regulator: bool = True,
    estimate: dict[str, float] | None = None,
) -> list[tuple[float, str, bool]]:
    out = []
    t = start
    while t < start + seconds:
        for unit_id, on in shedder.step(t, True, grid, units, True, percent, has_regulator, estimate or {}):
            out.append((t, unit_id, on))
        t += 10
    return out


def test_only_with_the_regulator_at_zero_the_smallest_goes_off_then_back_on() -> None:
    _, units, _ = roles([BIG, SMALL, MICRO])
    shedder = Shedder()
    # The regulator can still take the surplus: nothing goes off.
    assert _run(shedder, 0, 300, -1500, 48, units) == []
    # At 0 % and still exporting: after a minute the smallest off, a minute later the next.
    changes = _run(shedder, 300, 2 * ESCALATE_S + 20, -2500, 0, units)
    assert [(u, on) for _, u, on in changes] == [("c", False), ("b", False)]
    # The house imports with the regulator at 100 %: the smallest one off goes on again.
    t = 300 + 2 * ESCALATE_S + 20
    changes = _run(shedder, t, MIN_SWITCH_S + BACK_ON_S, 400, 100, units)
    assert [(u, on) for _, u, on in changes][:1] == [("c", True)]
    assert changes[0][0] - t >= BACK_ON_S


def test_without_a_regulator_a_unit_goes_off_only_for_more_export_than_it_gives() -> None:
    switch2k = Inverter("s", "", "switch", "switch.s", 2000.0)
    shedder = Shedder()
    assert _run(shedder, 0, 300, -800, None, [switch2k], has_regulator=False, estimate={"s": 1200}) == []
    changes = _run(shedder, 300, 120, -2500, None, [switch2k], has_regulator=False, estimate={"s": 1200})
    assert [(u, on) for _, u, on in changes] == [("s", False)]


def test_a_positive_price_or_no_permission_brings_all_back() -> None:
    _, units, _ = roles([BIG, SMALL, MICRO])
    shedder = Shedder()
    _run(shedder, 0, 200, -3000, 0, units)
    assert shedder.off
    off = list(shedder.off)
    assert shedder.step(500, False, -3000, units, True, 0, True, {}) == [(u, True) for u in reversed(off)] and not shedder.off
    _run(shedder, 600, 200, -3000, 0, units)
    assert shedder.off and shedder.step(900, True, -3000, units, False, 0, True, {})  # the knob off
    assert not shedder.off


def test_the_old_single_inverter_becomes_the_list() -> None:
    items = from_legacy({"curtail_number": "number.limit", "curtail_inverter_w": 5000, "curtail_switch": "switch.export"})
    assert [(i["kind"], i["entity"], i["rated_w"]) for i in items] == [
        ("limit", "number.limit", 5000.0),
        ("export_limit", "switch.export", None),
    ]
    inverters = inverters_from_options({"curtail_inverters": items})
    assert [i.id for i in inverters] == ["inverter_1", "inverter_2"]
    assert from_legacy({}) == []
