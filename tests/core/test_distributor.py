"""Distributor over several sets (SPEC-meerdere-sets §4, M7b), with a small set model."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace

import pytest

from zephyr_core.distributor import FAST, PLANNED, Distributor, DistSet


@dataclass
class Model:
    """A set: starts after ``start_s`` from 0 W, then follows its setpoint; SOC from its energy."""

    key: str
    number: int
    soc: float
    capacity_kwh: float = 3.84
    max_w: float = 800.0
    start_s: float = 10.0
    pv: float = 0.0
    refuses: bool = False
    power: float = 0.0
    setpoint: int = 0
    _since: float | None = None
    starts: list[float] = field(default_factory=list)

    def view(self, min_soc: float = 10.0, max_soc: float = 100.0) -> DistSet:
        return DistSet(
            key=self.key,
            number=self.number,
            soc=self.soc,
            capacity_kwh=self.capacity_kwh,
            max_charge=0.0 if self.soc >= max_soc - 0.5 else self.max_w,
            max_deliver=0.0 if self.soc <= min_soc + 0.5 else self.max_w,
            power=self.power,
            pv=self.pv,
        )

    def run(self, now: float, setpoint: int, dt: float) -> None:
        if setpoint and not self.setpoint and self.power == 0:
            self._since = now
            self.starts.append(now)
        if not setpoint:
            self._since = None
        self.setpoint = setpoint
        ready = self._since is None or now - self._since >= self.start_s
        self.power = 0.0 if self.refuses or not ready else float(setpoint)
        self.soc += self.power * dt / 3600 / (self.capacity_kwh * 1000) * 100


def simulate(
    sets: list[Model],
    demand: Callable[[float], int],
    seconds: int,
    mode: str = "normal",
    dist: Distributor | None = None,
    start: float = 0.0,
) -> tuple[Distributor, list[dict[str, int]]]:
    dist = dist or Distributor()
    out: list[dict[str, int]] = []
    for t in range(seconds):
        now = start + float(t)
        result = dist.step(now, demand(now), [m.view() for m in sets], mode)
        for m in sets:
            m.run(now, result.setpoints[m.key], 1.0)
        out.append(result.setpoints)
    return dist, out


def _tester_sets() -> list[Model]:
    """The tester's setup: 3 × SF 800 Plus with one AB2000L each, no own solar."""
    return [Model("a", 1, 60.0), Model("b", 2, 60.0), Model("c", 3, 60.0)]


def test_one_set_is_a_pass_through() -> None:
    m = Model("a", 1, 50.0)
    dist, out = simulate([m], lambda t: -500, 30)
    assert all(o == {"a": -500} for o in out)
    assert dist.counts["violations"] == 0


def test_low_demand_keeps_one_set_and_swaps_at_five_points() -> None:
    """T2: one set at a time; a swap when the SOC gap reaches 5 points, first on then off."""
    sets = [Model("a", 1, 62.0, capacity_kwh=1.0), Model("b", 2, 60.0, capacity_kwh=1.0)]
    dist, out = simulate(sets, lambda t: -300, 3 * 3600)
    assert dist.counts["violations"] == 0
    assert dist.counts["swaps"] >= 1
    assert max(sum(1 for v in o.values() if v) for o in out[-600:]) <= 2
    assert abs(sets[0].soc - sets[1].soc) <= 6


def test_tester_demand_up_and_down() -> None:
    """Tester scenario: 300 → 2400 → 300 W over 3 sets of 800 W."""
    sets = _tester_sets()

    def demand(t: float) -> int:
        return -300 if t < 600 else -2400 if t < 1800 else -300

    dist, out = simulate(sets, demand, 3000)
    assert dist.counts["violations"] == 0
    assert sum(1 for v in out[599].values() if v) == 1
    assert sum(1 for v in out[1700].values() if v) == 3
    assert sum(abs(v) for v in out[1700].values()) == 2400
    assert sum(1 for v in out[-1].values() if v) == 1
    assert all(len(m.starts) <= 12 for m in sets)
    # Two adds (one per step, not during a start-up), each after the saturation delay.
    assert dist.counts["added"] + dist.counts["added_fast"] == 2


def test_six_sets_follow_a_large_demand() -> None:
    sets = [Model(k, i + 1, 70.0 - i) for i, k in enumerate("abcdef")]
    dist, out = simulate(sets, lambda t: -300 if t < 300 or t > 1500 else -4000, 2400)
    assert dist.counts["violations"] == 0
    # 4000 W is above 85 % of 5 × 800 W, so the sixth set joins too (§4.4).
    assert sum(1 for v in out[1400].values() if v) == 6
    assert sum(abs(v) for v in out[1400].values()) == 4000
    assert sum(1 for v in out[-1].values() if v) == 1


def test_a_set_going_offline_is_replaced() -> None:
    """T5: a set that drops out counts as 0 at once; another one is added."""
    sets = _tester_sets()
    dist, _ = simulate(sets, lambda t: -1500, 120)
    gone = next(k for k in dist.active)
    rest = [m for m in sets if m.key != gone]
    dist2, out = simulate(rest, lambda t: -1500, 60, dist=dist, start=120)
    assert gone not in dist2.active and sum(abs(v) for v in out[-1].values()) == 1500


def test_unequal_soc_uses_the_fullest_set_only() -> None:
    """T6."""
    sets = [Model("a", 1, 40.0), Model("b", 2, 80.0)]
    _dist, out = simulate(sets, lambda t: -500, 60)
    assert out[-1] == {"a": 0, "b": -500}


def test_unequal_capacity_falls_evenly() -> None:
    """T7: shares by capacity, so both sets lose the same %."""
    sets = [Model("a", 1, 70.0, capacity_kwh=11.0, max_w=2400), Model("b", 2, 70.0, capacity_kwh=5.8, max_w=2400)]
    dist, _ = simulate(sets, lambda t: -3000, 1800)
    assert dist.counts["violations"] == 0
    assert abs(sets[0].soc - sets[1].soc) <= 3


def test_a_set_that_does_not_start_is_skipped() -> None:
    """T9 and the cold battery: a command but no power; after 15 s the next set, 5 min blocked."""
    sets = [Model("a", 1, 70.0, refuses=True), Model("b", 2, 60.0)]
    dist, out = simulate(sets, lambda t: -500, 60)
    assert dist.counts["failed_starts"] == 1
    assert out[-1] == {"a": 0, "b": -500}
    assert dist.diagnostics(60)["sets"]["a"]["blocked_s"] > 200


def test_direction_change_never_runs_sets_against_each_other() -> None:
    """T12."""
    sets = _tester_sets()
    dist, out = simulate(sets, lambda t: -1500 if t < 300 else 400, 600)
    assert dist.counts["violations"] == 0
    for o in out:
        signs = {v > 0 for v in o.values() if v}
        assert len(signs) <= 1
    assert sum(1 for v in out[-1].values() if v) == 1 and out[-1][dist.active[0]] == 400


def test_full_set_leaves_and_another_takes_over() -> None:
    """T13: a full set gets 0 at once; the next one starts."""
    sets = [Model("a", 1, 99.4, max_w=2400, capacity_kwh=0.05), Model("b", 2, 50.0, max_w=2400)]
    dist, out = simulate(sets, lambda t: 1000, 120)
    assert out[-1]["b"] == 1000
    assert dist.counts["violations"] == 0


def test_own_solar_passes_through_first() -> None:
    """T19 / §4.7 example: 1500 W, set a with 600 W own solar → a 1050, b 450."""
    a = DistSet("a", 1, 60.0, 11.0, 2400, 2400, -1500.0, pv=600.0)
    b = DistSet("b", 2, 60.0, 11.0, 2400, 2400, 0.0)
    dist = Distributor()
    dist.step(0.0, -1500, [a, b])
    dist.active = ["a", "b"]  # both running (as after adding)
    result = dist.step(1.0, -1500, [a, replace(b, power=-450.0)])
    assert result.setpoints == {"a": -1050, "b": -450}


def test_planned_grid_charge_adds_without_waiting() -> None:
    """§4.11: the planner's grid charging adds sets without the 15 s delay (one per start-up)."""
    sets = _tester_sets()
    dist, out = simulate(sets, lambda t: 2400, 60, mode=PLANNED)
    assert sum(1 for v in out[-1].values() if v) == 3
    assert dist.counts["added_fast"] == 0


def test_fast_mode_starts_all_three_seconds_apart() -> None:
    sets = _tester_sets()
    _dist, out = simulate(sets, lambda t: -2400, 30, mode=FAST)
    starts = sorted(t for m in sets for t in m.starts)
    assert starts == [0.0, 3.0, 6.0]
    assert sum(abs(v) for v in out[-1].values()) == 2400


@pytest.mark.parametrize("demand", [-90, -150, -810, -1610])
def test_shares_respect_the_minimum_and_the_maximum(demand: int) -> None:
    sets = [DistSet(k, i + 1, 50.0, 3.84, 800, 800, -400.0) for i, k in enumerate("abc")]
    dist = Distributor()
    dist.step(0.0, demand, sets)
    dist.active = ["a", "b", "c"]
    for state in dist._states.values():
        state.start_at = None
    result = dist.step(1.0, demand, sets)
    values = [abs(v) for v in result.setpoints.values()]
    assert all(v == 0 or v >= 100 or abs(demand) < 100 for v in values)
    assert all(v <= 800 for v in values)
    assert sum(values) == min(abs(demand), 2400) // 10 * 10
    assert dist.counts["violations"] == 0
