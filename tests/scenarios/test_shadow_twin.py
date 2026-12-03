"""Shadow mode with the twin: another system drives the set, ZEPHYR computes alongside.

The yardstick is ZEPHYR live on the same house: the shadow run must predict its
writes, direction swaps and grid energy, whatever the other system does.
"""

from __future__ import annotations

import random

from sim.device import SimSet
from sim.runner import Profile, Simulation, energy_wh, writes
from zephyr_core.engine import Mode, ZephyrEngine
from zephyr_core.settings import Settings

DURATION = 1800
NERVOUS = Settings(deadband=5, target_grid_charge=0, noise_band=0, min_command_step=10)
"""Another controller that corrects every few watts: the hardest case for a shadow run."""


def _house(seed: int = 1) -> tuple[Profile, Profile]:
    rng = random.Random(seed)
    noise: dict[int, float] = {}

    def load(t: float) -> float:
        k = int(t)
        if k not in noise:
            noise[k] = rng.gauss(0, 25)
        return 450 + noise[k] + (2100 if 600 <= t < 640 else 0) + (900 if 1000 <= t < 1300 else 0)

    def solar(t: float) -> float:
        return 2400.0 if t < 1400 else 300.0

    return load, solar


def _shadow(other: Settings, mode: Mode = Mode.ZERO_METER) -> tuple[Simulation, ZephyrEngine, list[int]]:
    load, solar = _house()
    observer = ZephyrEngine()
    observer.enable_twin()
    # A 2400 Pro starts in ~10 s from standby (REF-zendure-catalogus §1a): the twin uses that too.
    sim = Simulation(load=load, solar=solar, settings=other, mode=mode, observer=observer, sets=[SimSet(startup=10.0)])
    trace = sim.run(DURATION)
    power = [c for _, r in trace.shadow for c in r.commands if c.kind == "power"]
    swaps = sum(1 for c in power if "acMode" in c.props)
    return sim, observer, [len(power), swaps]


def _live() -> tuple[int, int, float, float]:
    load, solar = _house()
    sim = Simulation(load=load, solar=solar, sets=[SimSet(startup=10.0)])
    trace = sim.run(DURATION)
    swaps = sum(1 for _, w in sim.sets[0].writes if "acMode" in w)
    return writes(sim), swaps, energy_wh(trace, +1), energy_wh(trace, -1)


def test_twin_predicts_live_control_while_another_controller_drives_the_set() -> None:
    live_writes, live_swaps, live_import, live_export = _live()
    for other in (Settings(), NERVOUS):
        _, observer, (shadow_writes, shadow_swaps) = _shadow(other)
        # Most writes are ±30 W corrections in the house's noise; their count depends on the phase
        # (the 30 s solar start window shifted it), so the margin is wide.
        assert abs(shadow_writes - live_writes) <= 0.4 * live_writes
        assert shadow_swaps == live_swaps
        summary = observer.twin_summary()
        assert summary is not None
        assert abs(summary["import_wh_zephyr"] - live_import) < 6
        assert abs(summary["export_wh_zephyr"] - live_export) < 6


def test_twin_ignores_a_grid_charge_by_the_other_system() -> None:
    """The other system charges at full power from the grid (a planned cheap hour): the twin
    still charges only from the solar surplus, as ZEPHYR live would."""
    sim, observer, _ = _shadow(Settings(), Mode.FAST_CHARGE)
    assert max(s.power for s in sim.sets) > 2000  # the real set charges flat out
    summary = observer.twin_summary()
    assert summary is not None
    _, _, live_import, _ = _live()
    assert summary["import_wh_measured"] > 10 * max(live_import, 1)  # the real grid charge
    assert abs(summary["import_wh_zephyr"] - live_import) < 6


def test_shadow_with_three_sets_shares_over_their_twins() -> None:
    """M7b, the tester's setup: 3 × 800 W, no own solar, another controller drives the real sets.
    In shadow ZEPHYR shares over the three twins: one set for a small demand, all three for 2400 W."""

    def load(t: float) -> float:
        return 300.0 if t < 300 or t >= 1200 else 2400.0

    observer = ZephyrEngine()
    observer.enable_twin()
    sets = [SimSet(serial=f"EEB4AEXAMPLE00{i}", capacity_kwh=3.84, soc=60.0 + i, max_power=800.0) for i in range(3)]
    sim = Simulation(load=load, solar=lambda t: 0.0, sets=sets, observer=observer)
    trace = sim.run(1800)
    working = [sum(1 for v in r.targets.values() if v) for t, r in trace.shadow]
    times = [t for t, _ in trace.shadow]
    at = {round(t): n for t, n in zip(times, working, strict=True)}
    assert at[290] == 1 and at[1150] == 3 and at[1790] == 1
    view = observer.distributor_view(1800.0)
    assert view is not None and view["counts"]["violations"] == 0
    # M7c: the simulated live controller shares over the sets too, so the observer follows its
    # removals (``followed``) instead of removing on its own.
    assert view["counts"]["added"] + view["counts"]["added_fast"] >= 2
    assert view["counts"]["removed"] + view["counts"]["followed"] >= 2
    summary = observer.twin_summary()
    assert summary is not None
    # Grid import while the twins follow: only the start-ups (≈ 10 s per added set) and the minimum on-time.
    assert summary["import_wh_zephyr"] < 40
