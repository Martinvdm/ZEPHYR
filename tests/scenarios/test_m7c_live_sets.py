"""M7c: live control shares over several sets with the distributor (SPEC-meerdere-sets §4)."""

from __future__ import annotations

from sim.device import SimSet
from sim.runner import Simulation, constant
from zephyr_core.settings import Settings


def _sets(n: int, max_power: float = 800.0) -> list[SimSet]:
    return [SimSet(serial=f"EEB4AEXAMPLE0{i:02d}", capacity_kwh=3.84, soc=60.0 + i, max_power=max_power, startup=5.0) for i in range(n)]


def _working(sim: Simulation, t0: float, t1: float) -> int:
    """Sets that delivered over most of [t0, t1)."""
    return sum(1 for s in sim.sets if s.power < -50)


def test_tester_three_sets_live_300_2400_300() -> None:
    def load(t: float) -> float:
        return 300.0 if t < 300 or t >= 1200 else 2400.0

    sim = Simulation(load=load, solar=constant(0.0), sets=_sets(3))
    sim.engine.set_live(True, 0.0, [])
    counts: dict[int, int] = {}

    def watch(t: float, grid: float, battery: float, result: object) -> None:
        counts[round(t)] = sum(1 for s in sim.sets if s.power < -50)

    sim.tally = watch  # type: ignore[assignment]
    tr = sim.run(1800)
    assert counts[290] == 1 and counts[1150] == 3 and counts[1790] == 1
    assert max(-b for b in tr.battery) <= 2400 + 50
    view = sim.engine.distributor.diagnostics(1800.0)
    assert view["counts"]["violations"] == 0 and view["counts"]["failed_starts"] == 0
    # Each set gets its own commands (not everything to set 1).
    assert all(any(w.get("outputLimit") for _, w in s.writes) for s in sim.sets)


def test_six_sets_cover_a_large_demand() -> None:
    # 6 × 800 W need more than the default 16 A group: on a 25 A group (≈ 5.2 kW).
    sim = Simulation(load=constant(4500.0), solar=constant(0.0), sets=_sets(6), settings=Settings(max_soc=95, group_fuse=25))
    sim.engine.set_live(True, 0.0, [])
    tr = sim.run(300)
    assert sum(1 for s in sim.sets if s.power < -50) == 6
    assert min(tr.grid[-30:]) < 200 and max(tr.grid[-30:]) < 400  # 4.5 kW of 4.8 covered


def test_group_fuse_16a_by_default_with_three_2400_sets() -> None:
    """S9: 3 × 2400 W on one group, *Groep van de sets* empty → 16 A × 230 V × 90 % ≈ 3.3 kW."""
    sim = Simulation(load=constant(6000.0), solar=constant(0.0), sets=_sets(3, max_power=2400.0))
    sim.engine.set_live(True, 0.0, [])
    tr = sim.run(300)
    assert max(-b for b in tr.battery[60:]) <= 16 * 230 * 0.9 + 20


def test_one_set_is_unchanged() -> None:
    """T1: with one set the distributor is not used."""
    sim = Simulation(load=constant(500.0), solar=constant(0.0), sets=_sets(1))
    sim.engine.set_live(True, 0.0, [])
    sim.run(120)
    assert sim.engine.distributor.active == []


def test_t21_all_sets_active_catches_the_step() -> None:
    """T21 (SPEC-meerdere-sets §10.3): two sets, demand 300 → 2500 W. With *All sets active* both
    work from 2 × min_power, and the grid takes less at the step than without the option."""
    from dataclasses import replace

    def load(t: float) -> float:
        return 300.0 if t < 300 else 1500.0

    def run(all_active: bool) -> tuple[Simulation, float, int]:
        settings = replace(Settings(max_soc=95), all_sets_active=all_active, min_power=100)
        sim = Simulation(load=load, solar=constant(0.0), sets=_sets(2), settings=settings)
        sim.engine.set_live(True, 0.0, [])
        counts: dict[int, int] = {}

        def watch(t: float, grid: float, battery: float, result: object) -> None:
            counts[round(t)] = sum(1 for s in sim.sets if s.power < -50)

        sim.tally = watch  # type: ignore[assignment]
        tr = sim.run(400)
        per_s = len(tr.grid) // 400
        step_wh = sum(max(0.0, g) for g in tr.grid[300 * per_s : 360 * per_s]) / 3600 / per_s
        return sim, step_wh, counts[290]

    sim, with_option, before = run(True)
    _plain, without, plain_before = run(False)
    assert before == 2 and plain_before == 1  # 300 W: two sets of 150 W vs one
    assert with_option < without
    assert sim.engine.distributor.diagnostics(400.0)["counts"]["violations"] == 0
