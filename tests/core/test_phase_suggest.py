"""OPDRACHT-sets-naam-fase §5: which phase a set is on, from its jumps."""

from __future__ import annotations

from zephyr_core.phase_suggest import PhaseSuggest


def _jumps(s: PhaseSuggest, key: str, phase: int, count: int, t0: float = 0.0, other: tuple[str, int] | None = None) -> float:
    """``count`` jumps of 800 W of set ``key`` on phase index ``phase``; the meter follows 2 s later."""
    base = [300.0, 400.0, 500.0]
    t = t0
    power = 0.0
    for _ in range(count):
        s.report(key, t, power)
        for _ in range(5):
            s.phases(t, base)
            t += 1
        power = 800.0 - power
        s.report(key, t, power)
        base[phase] += 800.0 if power else -800.0
        if other is not None:
            base[other[1]] += 600.0
            s.report(other[0], t, 600.0)
        for _ in range(12):
            s.phases(t, base)
            t += 1
        t += 20
    return t


def test_ten_clear_jumps_on_one_phase_suggest_it() -> None:
    s = PhaseSuggest()
    t = _jumps(s, "a", 1, 9)
    assert s.suggestion("a") is None  # fewer than 10
    _jumps(s, "a", 1, 3, t)
    assert s.suggestion("a") == {"phase": "L2", "hits": 12, "total": 12}


def test_jumps_together_with_another_set_do_not_count() -> None:
    s = PhaseSuggest()
    _jumps(s, "a", 0, 12, other=("b", 2))
    assert s.suggestion("a") is None and s.counts.get("a") is None


def test_a_spread_does_not_suggest_and_restore() -> None:
    s = PhaseSuggest()
    t = _jumps(s, "a", 0, 7)
    _jumps(s, "a", 2, 5, t)
    assert s.suggestion("a") is None  # 7 of 12 on L1: under 80 %
    again = PhaseSuggest()
    again.restore(s.as_dict())
    assert again.view()["a"]["total"] == 12 and again.view()["a"]["L1"] == 7
