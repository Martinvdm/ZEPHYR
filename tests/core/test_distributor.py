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
    dist = Distributor()
    dist.swap_kwh = 0.0  # the 5-point rule alone
    dist, out = simulate(sets, lambda t: -300, 3 * 3600, dist=dist)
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
    """T9 and the cold battery: a command but no power; from idle after 45 s the next set, first 60 s blocked."""
    sets = [Model("a", 1, 70.0, refuses=True), Model("b", 2, 60.0)]
    dist, out = simulate(sets, lambda t: -500, 80)
    assert dist.counts["failed_starts"] == 1
    assert out[-1] == {"a": 0, "b": -500}
    assert 0 < dist.diagnostics(80)["sets"]["a"]["blocked_s"] <= 60


def test_a_slow_start_from_idle_is_no_failure() -> None:
    """Live 4-12: an 800 Plus at 0 W needed more than 15 s to deliver again."""
    sets = [Model("a", 1, 70.0, start_s=25.0), Model("b", 2, 60.0)]
    dist, out = simulate(sets, lambda t: -500, 60)
    assert dist.counts["failed_starts"] == 0
    assert out[-1]["a"] == -500 and dist.learned_start("a")["cold_s"] == pytest.approx(25.0, abs=1.0)


def test_never_all_sets_blocked() -> None:
    """Live 4-12: three failed starts in a row left no set at all (2.3 kW from the grid for minutes)."""
    sets = [Model("a", 1, 70.0, refuses=True), Model("b", 2, 60.0, refuses=True), Model("c", 3, 50.0, refuses=True)]
    dist, out = simulate(sets, lambda t: -500, 200)
    assert dist.counts["failed_starts"] >= 2
    assert all(any(step.values()) for step in out)  # at every moment some set has the demand
    # They come back: the next one tries again as soon as nothing else is left.
    for m in sets:
        m.refuses = False
    simulate(sets, lambda t: -500, 60, dist=dist, start=200.0)
    assert sum(abs(m.power) for m in sets) == pytest.approx(500, abs=20)


def test_the_set_whose_block_ends_first_tries_again() -> None:
    dist = Distributor()
    dist.swap_kwh = 0.0  # the 5-point rule alone
    for key in ("a", "b"):
        dist._state(key).blocked_until = 500.0 if key == "a" else 300.0
    sets = [Model("a", 1, 70.0), Model("b", 2, 60.0)]
    result = dist.step(100.0, -500, [m.view() for m in sets], "normal")
    assert result.active == ("b",) and dist.counts["unblocked"] == 1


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


# --- takeover of the real state (OPDRACHT-M7b-overname-historie §1) ------------------------------


def _three(soc: tuple[float, float, float], power2: float = -470.0) -> list[DistSet]:
    return [
        DistSet("1", 1, soc[0], 3.84, 800, 800, 0.0),
        DistSet("2", 2, soc[1], 3.84, 800, 800, power2),
        DistSet("3", 3, soc[2], 3.84, 800, 800, 0.0),
    ]


def test_takeover_keeps_the_set_that_runs() -> None:
    """Set 2 delivers 470 W, 1 and 3 stand still, SOC 72/68/69 (4 points): set 2 stays the one."""
    dist = Distributor()
    result = dist.step(0.0, -470, _three((72.0, 68.0, 69.0)))
    assert result.adopted == ("2",) and result.active == ("2",)
    assert result.setpoints == {"1": 0, "2": -470, "3": 0}
    assert dist.takeover is not None and dist.takeover["sets"] == ["2"]
    for t in range(1, 1200):
        result = dist.step(float(t), -470, _three((72.0, 68.0, 69.0)))
    assert result.active == ("2",) and dist.counts["swaps"] == 0


def test_takeover_then_a_swap_by_the_rules_not_at_once() -> None:
    """SOC 75/68/69 (7 points): first the takeover; the swap waits for the minimum on-time."""
    dist = Distributor()
    dist.swap_kwh = 0.0  # the 5-point rule alone
    sets = _three((75.0, 68.0, 69.0))
    assert dist.step(0.0, -470, sets).active == ("2",)
    for t in range(1, 299):
        assert dist.step(float(t), -470, sets).active == ("2",)
    # After 5 minutes: set 1 starts (first on), set 2 still gives power until set 1 runs.
    result = dist.step(300.0, -470, sets)
    assert "1" in result.active and "2" in result.active
    started = [replace(s, power=-470.0) if s.key == "1" else s for s in sets]
    result = dist.step(305.0, -470, started)
    assert result.active == ("1",) and dist.counts["swaps"] == 1


def test_nothing_runs_then_the_ranking_as_before() -> None:
    dist = Distributor()
    result = dist.step(0.0, -470, _three((72.0, 68.0, 69.0), power2=0.0))
    assert result.adopted == () and result.active == ("1",)


def test_shadow_follows_the_other_controller_and_counts_own_swaps() -> None:
    """Shadow mode: the other controller moves from set 2 to set 3 → follow, not a would-swap.
    Later ZEPHYR itself would prefer set 1 (7 points better) → would_swap +1, but it keeps following."""
    dist = Distributor()
    dist.swap_kwh = 0.0  # the 5-point rule alone
    twins = _three((70.0, 68.0, 69.0), power2=0.0)
    real = {"1": 0.0, "2": -470.0, "3": 0.0}
    assert dist.step(0.0, -470, twins, real=real, follow=True).active == ("2",)
    real = {"1": 0.0, "2": 0.0, "3": -470.0}
    result = dist.step(10.0, -470, twins, real=real, follow=True)
    assert result.active == ("3",) and result.adopted == ("3",) and dist.counts["followed"] == 1
    assert dist.counts["would_swap"] == 0
    better = _three((76.0, 68.0, 69.0), power2=0.0)
    for t in range(11, 400):
        result = dist.step(float(t), -470, better, real=real, follow=True)
    assert result.active == ("3",)  # no own swap in shadow mode
    assert dist.counts["would_swap"] == 1 and dist.would_swap[0]["to"] == "1"


def test_a_slow_set_is_kept_when_no_other_can_take_over() -> None:
    dist = Distributor()
    dist._state("b").blocked_until = 1000.0
    sets = [Model("a", 1, 70.0, refuses=True), Model("b", 2, 60.0)]
    dist, out = simulate(sets, lambda t: -500, 60, dist=dist)
    assert dist.counts["failed_starts"] == 0 and dist.counts["slow_starts"] == 1
    assert out[-1] == {"a": -500, "b": 0}


def test_a_set_that_shows_power_gets_more_time() -> None:
    """A start counts as progress once the set shows power: 15 s more from there, also past 45 s."""
    dist = Distributor()
    a = Model("a", 1, 70.0)
    b = Model("b", 2, 60.0)
    for t in range(80):
        now = float(t)
        result = dist.step(now, -500, [a.view(), b.view()], "normal")
        sp = result.setpoints["a"]
        a.setpoint = sp
        a.power = 0.0 if t < 40 else (-100.0 if t < 55 else float(sp))  # trickles from 40 s, full at 55 s
        b.run(now, result.setpoints["b"], 1.0)
    assert dist.counts["failed_starts"] == 0 and a.power == -500


def test_the_model_cold_start_until_learned() -> None:
    """An 800 Plus from 0 W: 17 s from the device table until its own cold starts are learned."""
    dist = Distributor()
    one = DistSet("a", 1, 50.0, 1.92, 800.0, 800.0, 0.0, startup_s=5.0, cold_startup_s=17.0)
    two = DistSet("b", 2, 50.0, 1.92, 800.0, 800.0, 0.0, startup_s=5.0, cold_startup_s=17.0)
    dist.step(0.0, -500, [one, two], "normal")
    assert dist.learned_start("a") == {"cold_s": 17.0, "awake_s": 5.0}


def test_a_slower_model_gets_more_room_by_itself() -> None:
    """The timeout from 0 W follows the learned cold start: twice it, at least 45 s."""
    dist = Distributor()
    dist._state("a").cold_times = [30.0, 32.0, 31.0]
    assert dist.start_timeout("a", True) == 62.0
    assert dist.start_timeout("a", False) == 15.0
    assert dist.start_timeout("b", True) == 45.0


def test_a_kept_slow_set_still_learns_its_start_time() -> None:
    dist = Distributor()
    dist._state("b").blocked_until = 1000.0
    sets = [Model("a", 1, 70.0, start_s=60.0), Model("b", 2, 60.0)]
    simulate(sets, lambda t: -500, 90, dist=dist)
    assert dist.counts["slow_starts"] == 1 and dist.counts["failed_starts"] == 0
    assert dist.learned_start("a")["cold_s"] == pytest.approx(60.0, abs=1.0)
    assert dist.start_timeout("a", True) == pytest.approx(120.0, abs=2.0)


def test_failed_starts_of_the_last_hour() -> None:
    dist = Distributor()
    dist._state("a").failed_at = [100.0, 3000.0]
    dist._state("b").failed_at = [3500.0]
    assert dist.failed_last_hour(3800.0) == {"a": 1, "b": 1}


def _night(swap_kwh: float) -> tuple[Distributor, list[Model]]:
    """OPDRACHT-verdeler-opties §2: 3 × 1.92 kWh at 60 %, 200 W for 8 hours."""
    sets = [Model(k, n, 60.0, capacity_kwh=1.92) for k, n in (("a", 1), ("b", 2), ("c", 3))]
    dist = Distributor()
    dist.swap_kwh = swap_kwh
    dist, _ = simulate(sets, lambda t: -200, 8 * 3600, dist=dist)
    return dist, sets


def test_small_sets_swap_by_kwh_at_night() -> None:
    by_points, sets_p = _night(0.0)
    by_kwh, sets_k = _night(0.4)
    assert by_points.counts["swaps"] >= 10
    assert by_kwh.counts["swaps"] <= 4
    spread = max(m.soc for m in sets_k) - min(m.soc for m in sets_k)
    assert spread <= 0.4 / 1.92 * 100 + 2
    # The same energy out in total.
    assert sum(m.soc for m in sets_k) == pytest.approx(sum(m.soc for m in sets_p), abs=1.0)


def test_large_sets_unchanged_by_the_kwh_rule() -> None:
    """2 × 11 kWh: 5 % is 0.55 kWh, more than 0.4 kWh: the points decide as before."""

    def run(swap_kwh: float) -> int:
        sets = [Model("a", 1, 62.0, capacity_kwh=11.0, max_w=2400), Model("b", 2, 60.0, capacity_kwh=11.0, max_w=2400)]
        dist = Distributor()
        dist.swap_kwh = swap_kwh
        dist, _ = simulate(sets, lambda t: -1000, 6 * 3600, dist=dist)
        return dist.counts["swaps"]

    assert run(0.4) == run(0.0)


def test_charging_after_an_uneven_night_ends_together() -> None:
    """§3: 0.540 / 0.752 / 0.352 kWh, grid charging 2 400 W to 80 %: all three close to 80 % together."""
    caps = 1.92
    sets = [
        Model(k, n, kwh / caps * 100, capacity_kwh=caps, max_w=1000.0) for k, n, kwh in (("a", 1, 0.540), ("b", 2, 0.752), ("c", 3, 0.352))
    ]
    dist = Distributor()
    full_at: dict[str, int] = {}
    for t in range(3 * 3600):
        views = [replace(m.view(max_soc=80.0)) for m in sets]
        result = dist.step(float(t), 2400, views, "planned")
        for m in sets:
            m.run(float(t), result.setpoints[m.key], 1.0)
            if m.soc >= 79.5 and m.key not in full_at:
                full_at[m.key] = t
        if len(full_at) == 3:
            break
    assert len(full_at) == 3
    # Without the pull towards equal SOC set 2 would be full ~25 min before set 3.
    assert max(full_at.values()) - min(full_at.values()) <= 10 * 60


def test_the_minimum_share_follows_min_power() -> None:
    # MEET-W9 §7.1.4: with a 50 W minimum two sets may share 150 W (75 W each); with 100 W one takes it.
    sets = [DistSet(k, i + 1, 50.0, 3.84, 800, 800, -400.0) for i, k in enumerate("ab")]

    def shares(least: float) -> list[float]:
        dist = Distributor()
        dist.min_share = (least, least)
        dist.step(0.0, -150, sets)
        dist.active = ["a", "b"]
        for state in dist._states.values():
            state.start_at = None
        return sorted(abs(v) for v in dist.step(1.0, -150, sets).setpoints.values())

    assert shares(100) == [0, 150]
    assert min(shares(50)) >= 50


def _all_active(
    demand: int, seconds: int, equal: bool = False, socs: tuple[float, ...] = (80.0, 50.0, 30.0)
) -> tuple[Distributor, dict[str, int]]:
    dist = Distributor()
    dist.all_active, dist.equal_power, dist.min_share = True, equal, (50.0, 100.0)
    sets = [DistSet(k, i + 1, soc, 1.92, 800, 800, 0.0) for i, (k, soc) in enumerate(zip("abc", socs, strict=True))]
    out: dict[str, int] = {}
    for t in range(seconds):
        result = dist.step(float(t), demand, sets)
        out = dict(result.setpoints)
        sets = [replace(s, power=float(out.get(s.key, 0))) for s in sets]  # starts at once
    return dist, out


def test_all_sets_active_starts_every_set_when_each_gets_its_minimum() -> None:
    # OPDRACHT-verdeler-opties §4: 600 W over three sets at once, 3 s apart; normally one set does it.
    dist, out = _all_active(-600, 20)
    assert sorted(dist.active) == ["a", "b", "c"]
    assert all(v < 0 for v in out.values()) and sum(out.values()) == -600
    _plain_dist = Distributor()
    sets = [DistSet(k, i + 1, 50.0, 1.92, 800, 800, 0.0) for i, k in enumerate("abc")]
    for t in range(20):
        _plain_dist.step(float(t), -600, sets)
    assert len(_plain_dist.active) == 1


def test_all_sets_active_below_the_minimum_keeps_fewer_sets() -> None:
    # 120 W with 50 W minimum: two sets (60 W each), not three (40 W).
    dist, out = _all_active(-120, 20)
    assert len(dist.active) == 2
    assert all(abs(v) >= 50 for v in out.values() if v)


def test_equal_power_ignores_the_soc() -> None:
    _dist, by_soc = _all_active(-900, 20)
    _dist, equal = _all_active(-900, 20, equal=True)
    assert by_soc["a"] < by_soc["c"]  # the fullest set delivers most
    assert equal["a"] == equal["b"] == equal["c"] == -300


def test_the_more_efficient_set_first_at_equal_soc() -> None:
    # PU5: equal SOC, b delivers 4 points more efficiently → b first; 1 point or unknown → as before.
    def first(eta_a: float | None, eta_b: float | None) -> str:
        sets = [
            DistSet("a", 1, 60.0, 1.92, 800, 800, 0.0, eta_deliver=eta_a),
            DistSet("b", 2, 60.0, 1.92, 800, 800, 0.0, eta_deliver=eta_b),
        ]
        dist = Distributor()
        dist.step(0.0, -300, sets)
        return dist.active[0]

    assert first(0.84, 0.88) == "b"
    assert first(0.87, 0.88) == "a"
    assert first(None, 0.88) == "a"
    # The SOC still comes first.
    sets = [DistSet("a", 1, 70.0, 1.92, 800, 800, 0.0, eta_deliver=0.80), DistSet("b", 2, 60.0, 1.92, 800, 800, 0.0, eta_deliver=0.90)]
    dist = Distributor()
    dist.step(0.0, -300, sets)
    assert dist.active[0] == "a"
