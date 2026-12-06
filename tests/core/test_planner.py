"""Planner (SPEC-planner §3, §10): near the brute-force optimum, sensible plans."""

from __future__ import annotations

import itertools
import random
import time

import pytest

from zephyr_core.planner import Action, Battery, PlannerSettings, Slot, plan, step

BAT = Battery(capacity_kwh=4.0, charge_kw=2.4, deliver_kw=2.4, eta_in=0.92, eta_out=0.92)
Q = 0.25


def objective(slots: list[Slot], actions: tuple[Action, ...], battery: Battery, energy: float, cfg: PlannerSettings) -> float:
    """Grid cost + switching costs − end value, as the planner weighs it."""
    total, prev = 0.0, Action.DELIVER
    for slot, a in zip(slots, actions, strict=True):
        if a is Action.EXPORT and slot.sell <= 0:
            return float("inf")
        group = Action.DELIVER if a is Action.EXPORT else a
        if group is Action.CHARGE and prev is not Action.CHARGE:
            total += cfg.charge_start_cost
        if group is Action.HOLD and prev is not Action.HOLD:
            total += cfg.hold_start_cost
        r = step(slot, battery, energy, a)
        total += r.cost + cfg.wear_cost * r.delivered + cfg.grid_charge_cost * r.grid_charged
        energy, prev = r.energy_after, group
    end_price = min(s.buy for s in slots) * (1.0 if cfg.allow_export else battery.eta_out)
    return total - energy * end_price


def brute_force(slots: list[Slot], battery: Battery, energy: float, cfg: PlannerSettings) -> float:
    actions = [Action.CHARGE, Action.HOLD, Action.DELIVER] + ([Action.EXPORT] if cfg.allow_export else [])
    return min(objective(slots, combo, battery, energy, cfg) for combo in itertools.product(actions, repeat=len(slots)))


def _random_slots(rng: random.Random, n: int) -> list[Slot]:
    out = []
    for _ in range(n):
        buy = rng.uniform(0.05, 0.45)
        solar = rng.choice([0.0, 0.0, rng.uniform(0, 1.0)])
        out.append(Slot(Q, buy, buy - 0.12 + rng.uniform(-0.02, 0.02), rng.uniform(0.05, 0.6), solar))
    return out


@pytest.mark.parametrize(("allow_export", "wear", "grid"), [(False, 0.0, 0.0), (True, 0.0, 0.0), (True, 0.04, 0.0), (False, 0.03, 0.02)])
def test_within_half_a_cent_of_brute_force(allow_export: bool, wear: float, grid: float) -> None:
    rng = random.Random(7)
    cfg = PlannerSettings(steps=100, allow_export=allow_export, wear_cost=wear, grid_charge_cost=grid)
    for _ in range(12):
        slots = _random_slots(rng, 6 if allow_export else 7)
        energy = rng.uniform(0, BAT.capacity_kwh)
        result = plan(slots, BAT, energy, cfg)
        got = objective(slots, tuple(result.actions), BAT, energy, cfg)
        assert got <= brute_force(slots, BAT, energy, cfg) + 0.005


def test_charges_cheap_and_delivers_expensive() -> None:
    slots = [Slot(1.0, 0.10, 0.0, 0.3, 0.0)] * 4 + [Slot(1.0, 0.40, 0.2, 0.8, 0.0)] * 4
    result = plan(slots, Battery(4.0, 2.4, 2.4), 0.0)
    assert Action.CHARGE in result.actions[:4]
    assert result.actions[4:] == [Action.DELIVER] * 4
    assert all(s.grid_import == pytest.approx(0.0, abs=1e-9) for s in result.steps[4:6])


def test_no_charging_when_spread_does_not_cover_losses() -> None:
    slots = [Slot(1.0, 0.20, 0.0, 0.3, 0.0)] * 4 + [Slot(1.0, 0.21, 0.0, 0.3, 0.0)] * 4
    result = plan(slots, Battery(4.0, 2.4, 2.4), 0.0)
    assert Action.CHARGE not in result.actions


def test_holds_for_the_evening_peak() -> None:
    # Battery full; a mild price now and a high one later: keep the energy for later.
    slots = [Slot(1.0, 0.22, 0.0, 1.0, 0.0)] * 4 + [Slot(1.0, 0.45, 0.0, 1.0, 0.0)] * 4
    result = plan(slots, Battery(4.0, 2.4, 2.4), 4.0)
    assert result.actions[:4] == [Action.HOLD] * 4
    assert result.actions[4:] == [Action.DELIVER] * 4


def test_negative_export_price_never_exports() -> None:
    slots = [Slot(Q, -0.05, -0.10, 0.1, 1.0)] * 8
    result = plan(slots, BAT, 3.0, PlannerSettings(allow_export=True))
    assert Action.EXPORT not in result.actions
    assert all(s.cost >= -1e-9 or s.grid_export == 0 for s in result.steps)


def test_two_days_of_quarters_in_under_a_second() -> None:
    rng = random.Random(1)
    slots = _random_slots(rng, 192)
    start = time.perf_counter()
    plan(slots, Battery(9.4, 2.4, 2.4), 5.0, PlannerSettings(steps=40))
    assert time.perf_counter() - start < 1.0


def test_wear_cost_stops_cycling_for_a_small_spread() -> None:
    # Spread 0.10 → 0.30: worth cycling without wear, not with €0.25/kWh wear.
    slots = [Slot(1.0, 0.10, 0.0, 0.3, 0.0)] * 4 + [Slot(1.0, 0.30, 0.15, 0.8, 0.0)] * 4
    assert Action.CHARGE in plan(slots, Battery(4.0, 2.4, 2.4), 0.0).actions
    assert Action.CHARGE not in plan(slots, Battery(4.0, 2.4, 2.4), 0.0, PlannerSettings(wear_cost=0.25)).actions


def test_grid_charge_cost_stops_charging_for_a_cent() -> None:
    # Charge at 0.30 to save at 0.335 (η 0.92²): about a cent per kWh, gone with a €0.02 threshold.
    slots = [Slot(1.0, 0.30, 0.0, 0.0, 0.0)] * 2 + [Slot(1.0, 0.36, 0.20, 1.0, 0.0)] * 4
    assert Action.CHARGE in plan(slots, BAT, 0.0).actions
    assert Action.CHARGE not in plan(slots, BAT, 0.0, PlannerSettings(grid_charge_cost=0.02)).actions


def test_grid_charge_cost_leaves_solar_charging_alone() -> None:
    # Solar into the battery is no grid charging: the threshold does not hold it back.
    slots = [Slot(1.0, 0.30, 0.25, 0.1, 1.5)] * 2 + [Slot(1.0, 0.40, 0.30, 1.0, 0.0)] * 2
    r = step(slots[0], BAT, 0.0, Action.DELIVER)
    assert r.charged > 0 and r.grid_charged == 0


def test_surplus_at_a_negative_price_costs_unless_curtailed() -> None:
    full = Battery(1.0, 2.4, 2.4)
    slot = Slot(1.0, 0.30, -0.20, 0.5, 1.5)  # 1 kWh surplus, battery full
    exported = step(slot, full, 1.0, Action.HOLD)
    assert exported.grid_export == pytest.approx(1.0) and exported.cost == pytest.approx(0.20)
    curtailed = step(slot, full, 1.0, Action.HOLD, curtail=True)
    assert curtailed.grid_export == 0.0 and curtailed.cost == 0.0


def test_makes_room_before_a_negative_price_when_not_curtailed() -> None:
    """Full battery; cheap now, 0.5 kWh solar surplus at −0.30 later, expensive evening.

    Exported, the surplus costs 0.15: emptying the battery now (0.10) and storing the surplus
    wins. Curtailed, the surplus is free: keeping the full battery for the evening (0.40) wins.
    """
    slots = [Slot(1.0, 0.10, 0.0, 1.0, 0.0), Slot(1.0, 0.30, -0.30, 0.0, 0.5), Slot(1.0, 0.40, 0.10, 1.0, 0.0)]
    battery = Battery(1.0, 2.4, 2.4, eta_in=1.0, eta_out=1.0)
    exported = plan(slots, battery, 1.0, PlannerSettings(charge_start_cost=0, hold_start_cost=0))
    assert exported.actions[0] is Action.DELIVER  # empty it now, so the surplus goes in instead of out at −0.30
    curtailed = plan(slots, battery, 1.0, PlannerSettings(charge_start_cost=0, hold_start_cost=0, curtail=True))
    assert curtailed.actions[0] is not Action.DELIVER  # surplus is curtailed anyway: keep the energy for the evening
    assert curtailed.actions[2] is Action.DELIVER


def test_buffer_is_never_planned_away() -> None:
    """B37: with 1 kWh buffer and 1.5 kWh in the battery, only 0.5 kWh is delivered."""
    from zephyr_core.planner import Battery, Slot, plan

    battery = Battery(capacity_kwh=8.0, charge_kw=2.4, deliver_kw=2.4, eta_in=1.0, eta_out=1.0, reserve_kwh=1.0)
    slots = [Slot(hours=1.0, buy=0.40, sell=0.10, load_kwh=1.0, solar_kwh=0.0) for _ in range(4)]
    result = plan(slots, battery, 1.5)
    assert sum(s.delivered for s in result.steps) == pytest.approx(0.5)
    assert result.steps[-1].energy_after == pytest.approx(1.0)


def test_buffer_is_refilled_in_a_cheap_hour_not_in_an_expensive_one() -> None:
    from zephyr_core.planner import Action, Battery, PlannerSettings, Slot, plan

    battery = Battery(capacity_kwh=8.0, charge_kw=2.4, deliver_kw=2.4, eta_in=0.93, eta_out=0.93, reserve_kwh=1.0)
    cheap = Slot(hours=1.0, buy=0.20, sell=0.05, load_kwh=0.2, solar_kwh=0.0)
    dear = Slot(hours=1.0, buy=0.40, sell=0.05, load_kwh=0.2, solar_kwh=0.0)
    cfg = PlannerSettings(wear_cost=0.03, grid_charge_cost=0.01)
    result = plan([dear, cheap, dear, dear], battery, 0.2, cfg)  # 0.8 kWh short of the buffer
    assert result.actions[0] is not Action.CHARGE and result.actions[1] is Action.CHARGE
    assert result.steps[1].energy_after >= 1.0 - 1e-6
    # Flat prices: the buffer is still refilled (a safety stock, 30-11), not left for solar.
    flat_q = Slot(hours=0.25, buy=0.40, sell=0.05, load_kwh=0.05, solar_kwh=0.0)
    flat = plan([flat_q] * 16, battery, 0.2, cfg)
    assert flat.steps[-1].energy_after >= 1.0 - 0.2  # within one step of the planner's energy grid


def test_the_buffer_is_charged_on_top_of_a_profitable_charge() -> None:
    """30-11: with a buffer the plan charges more, in the cheapest hours (night cheap, evening dear)."""
    from zephyr_core.planner import Action, Battery, PlannerSettings, Slot, plan

    def q(buy: float, load: float) -> Slot:
        return Slot(hours=0.25, buy=buy, sell=0.05, load_kwh=load / 4, solar_kwh=0.0)

    slots = [q(0.33, 0.2)] * 16 + [q(0.38, 0.3)] * 48 + [q(0.45, 0.6)] * 24 + [q(0.38, 0.3)] * 8
    cfg = PlannerSettings(wear_cost=0.03)

    def run(reserve: float) -> tuple[float, list[Action]]:
        battery = Battery(capacity_kwh=11.0, charge_kw=2.4, deliver_kw=2.4, eta_in=0.92, eta_out=0.88, reserve_kwh=reserve)
        result = plan(slots, battery, 0.0, cfg)
        return sum(s.grid_charged for s in result.steps), result.actions

    without, _ = run(0.0)
    with_buffer, actions = run(1.1)
    assert without > 0
    assert with_buffer == pytest.approx(without + 1.1 / 0.92, abs=0.4)
    assert all(a is not Action.CHARGE for a in actions[16:])  # only in the cheap night


def _blocks(actions: list[Action]) -> int:
    return sum(1 for i, a in enumerate(actions) if a is Action.CHARGE and (i == 0 or actions[i - 1] is not Action.CHARGE))


def _scattered() -> list[Slot]:
    # Three single cheap quarters with expensive ones between them, then a costly evening.
    slots = []
    for _ in range(3):
        slots.append(Slot(Q, 0.20, 0.10, 0.05, 0.0))
        slots.append(Slot(Q, 0.45, 0.12, 0.05, 0.0))
    slots += [Slot(Q, 0.40, 0.20, 0.3, 0.0) for _ in range(6)]
    return slots


def test_charge_start_cost_joins_or_drops_scattered_blocks() -> None:
    # OPDRACHT-laadstart-kost: without a start cost three little blocks, with one at most one block.
    free = plan(_scattered(), BAT, 0.0, PlannerSettings(charge_start_cost=0.0, hold_start_cost=0.0))
    assert _blocks(free.actions) == 3
    costly = plan(_scattered(), BAT, 0.0, PlannerSettings(charge_start_cost=0.15, hold_start_cost=0.0))
    assert _blocks(costly.actions) <= 1


def test_running_charge_block_pays_no_new_start() -> None:
    slots = [Slot(Q, 0.20, 0.10, 0.05, 0.0)] + [Slot(Q, 0.40, 0.20, 0.3, 0.0) for _ in range(4)]
    cfg = PlannerSettings(charge_start_cost=0.5, hold_start_cost=0.0)
    assert plan(slots, BAT, 0.0, cfg, previous=Action.CHARGE).actions[0] is Action.CHARGE
    assert plan(slots, BAT, 0.0, cfg, previous=Action.HOLD).actions[0] is not Action.CHARGE


def test_solar_into_the_battery_under_hold_is_no_charge_start() -> None:
    # Midday surplus goes into the battery under H: no L, so the start cost does not apply.
    slots = [Slot(Q, 0.30, 0.05, 0.1, 0.8) for _ in range(4)] + [Slot(Q, 0.40, 0.20, 0.4, 0.0) for _ in range(4)]
    cheap = plan(slots, BAT, 0.0, PlannerSettings(charge_start_cost=0.0))
    dear = plan(slots, BAT, 0.0, PlannerSettings(charge_start_cost=5.0))
    assert Action.CHARGE not in dear.actions
    assert dear.steps[3].energy_after == pytest.approx(cheap.steps[3].energy_after)


# --- Scan #8: H0, hold with the solar surplus to the grid ----------------------------------------


def test_h0_when_exporting_the_solar_now_pays_more_than_storing_it() -> None:
    # Saldering: midday export pays as much as buying; the evening is only a little dearer, so
    # storing (η 0.93 × 0.93) loses money. The planner exports the surplus (H0) at noon.
    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4)
    noon = [Slot(0.25, 0.30, 0.30, 0.1, 0.6)] * 4
    evening = [Slot(0.25, 0.32, 0.32, 0.4, 0.0)] * 8
    result = plan(noon + evening, bat, 2.0)
    assert result.actions[:4] == [Action.HOLD_EXPORT] * 4
    assert all(s.charged == 0 for s in result.steps[:4])


def test_h_stores_the_solar_when_the_evening_is_much_dearer() -> None:
    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4)
    noon = [Slot(0.25, 0.10, 0.10, 0.1, 0.6)] * 4
    evening = [Slot(0.25, 0.40, 0.10, 0.4, 0.0)] * 8
    result = plan(noon + evening, bat, 0.0)
    assert Action.HOLD_EXPORT not in result.actions[:4]
    assert sum(s.charged for s in result.steps[:4]) > 1.5


def test_no_h0_without_surplus_or_at_a_negative_price() -> None:
    from zephyr_core.planner import options_for

    assert Action.HOLD_EXPORT not in options_for(Slot(0.25, 0.30, 0.30, 0.5, 0.2), False)  # no surplus
    assert Action.HOLD_EXPORT not in options_for(Slot(0.25, 0.30, -0.05, 0.1, 0.6), False)  # negative price
    assert Action.HOLD_EXPORT in options_for(Slot(0.25, 0.30, 0.30, 0.1, 0.6), False)


def test_h0_step_exports_the_surplus() -> None:
    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4)
    s = step(Slot(0.25, 0.30, 0.30, 0.1, 0.6), bat, 2.0, Action.HOLD_EXPORT)
    assert s.charged == 0 and s.energy_after == 2.0 and abs(s.grid_export - 0.5) < 1e-9


# --- Scan #7: the engine's thresholds in the planner ----------------------------------------------


def test_thresholds_small_surplus_and_demand_partly_served() -> None:
    from zephyr_core.battery_model import Thresholds

    ideal = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4)
    real = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4, thresholds=Thresholds(0.1, 0.25))
    cloudy = Slot(0.25, 0.30, 0.10, 0.05, 0.10)  # 200 W surplus on average: 80 % of 250 W
    assert abs(step(cloudy, ideal, 2.0, Action.HOLD).charged - 0.05) < 1e-9
    assert abs(step(cloudy, real, 2.0, Action.HOLD).charged - 0.04) < 1e-9
    sunny = Slot(0.25, 0.30, 0.10, 0.05, 0.20)  # 600 W surplus: all
    assert abs(step(sunny, real, 2.0, Action.HOLD).charged - 0.15) < 1e-9
    night = Slot(0.25, 0.30, 0.10, 0.02, 0.0)  # 80 W base load: 80 % of 100 W
    assert abs(step(night, ideal, 2.0, Action.DELIVER).delivered - 0.02) < 1e-9
    assert abs(step(night, real, 2.0, Action.DELIVER).delivered - 0.016) < 1e-9
    # Grid charging (L) and export (X) are not held back by them.
    assert step(cloudy, real, 2.0, Action.CHARGE).charged > 0.5
    assert step(night, real, 2.0, Action.EXPORT).delivered > 0.5


def test_thresholds_from_the_engine_settings() -> None:
    from zephyr_core.battery_model import Thresholds
    from zephyr_core.settings import Settings

    t = Thresholds.of(Settings())
    assert (t.min_power_kw, t.solar_start_kw) == (0.1, 0.25)


# --- Scan #9: the calibration rest in the plan ----------------------------------------------------


def test_no_delivering_in_the_calibration_rest() -> None:
    # Full at 16:00, the evening peak at 17:00: during the rest (2 h) the engine delivers nothing,
    # so the plan may not count on it.
    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4)
    peak = [Slot(0.25, 0.45, 0.10, 0.4, 0.0)] * 12 + [Slot(0.25, 0.20, 0.10, 0.4, 0.0)] * 4  # cheap night after
    free = plan(peak, bat, 5.0)
    assert free.actions[0] is Action.DELIVER
    rest = plan(peak, bat, 5.0, PlannerSettings(no_deliver_slots=8))
    assert all(a not in (Action.DELIVER, Action.EXPORT) for a in rest.actions[:8])
    assert all(s.delivered == 0 for s in rest.steps[:8])
    assert Action.DELIVER in rest.actions[8:12]
    assert rest.cost > free.cost  # the plan's cost now shows what the rest costs


# --- 2-12: use the buffer when a cheap refill comes soon -----------------------------------


def _evening_then_cheap_night() -> list[Slot]:
    evening = [Slot(0.25, 0.90, 0.10, 0.4, 0.0)] * 8  # 2 h expensive
    night = [Slot(0.25, 0.38, 0.10, 0.1, 0.0)] * 16  # cheap night after
    morning = [Slot(0.25, 0.60, 0.10, 0.3, 0.0)] * 8
    return evening + night + morning


def test_buffer_used_on_an_expensive_evening_and_refilled_at_night() -> None:
    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4, reserve_kwh=1.0)
    kept = plan(_evening_then_cheap_night(), bat, 1.5, PlannerSettings())
    assert min(s.energy_after for s in kept.steps[:8]) >= 1.0 - 1e-6  # default: the buffer stays
    used = plan(_evening_then_cheap_night(), bat, 1.5, PlannerSettings(buffer_release_hours=8))
    assert min(s.energy_after for s in used.steps[:8]) < 0.5  # into the buffer at € 0.90
    assert sum(s.buffer_used for s in used.steps) > 0.5
    assert used.steps[-1].energy_after >= 1.0 - 1e-6  # refilled before the end
    assert used.cost < kept.cost


def test_buffer_kept_without_a_cheap_refill_in_time() -> None:
    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4, reserve_kwh=1.0)
    dear = [Slot(0.25, 0.90, 0.10, 0.4, 0.0)] * 8 + [Slot(0.25, 0.80, 0.10, 0.1, 0.0)] * 40 + [Slot(0.25, 0.38, 0.10, 0.1, 0.0)] * 8
    result = plan(dear, bat, 1.5, PlannerSettings(buffer_release_hours=8))
    assert min(s.energy_after for s in result.steps[:8]) >= 1.0 - 1e-6  # cheap only after 12 h


def test_release_needs_a_real_gain() -> None:
    from zephyr_core.planner import release_buffer

    bat = Battery(capacity_kwh=5.0, charge_kw=2.4, deliver_kw=2.4, reserve_kwh=1.0)
    slots = [Slot(0.25, 0.45, 0.1, 0.4, 0.0), Slot(0.25, 0.40, 0.1, 0.1, 0.0)]
    # 0.40 / (0.93 × 0.93) + 0.05 ≈ 0.51 > 0.45: no gain, no release.
    assert not release_buffer(slots, bat, PlannerSettings(buffer_release_hours=8))[0].reserve_free


def test_efficiency_per_power_band() -> None:
    """§6: the band of one set's power decides the efficiency; outside the bands the fixed one."""
    from zephyr_core.planner import Action, Battery, Slot, step

    bands = ((0.0, 500.0, 0.80), (500.0, 1500.0, 0.88), (1500.0, 1e9, 0.92))
    bat = Battery(9.0, 2.4, 2.4, 0.93, 0.93, eta_in_bands=bands, eta_out_bands=bands)
    assert bat.eta_at(False, 0.075, 0.25) == 0.80  # 300 W
    assert bat.eta_at(False, 0.25, 0.25) == 0.88  # 1 kW
    assert bat.eta_at(True, 0.6, 0.25) == 0.92  # 2.4 kW
    assert Battery(9.0, 2.4, 2.4).eta_at(False, 0.075, 0.25) == 0.93  # no bands
    # Two sets of 1.2 kW: 2 kW total is 1 kW per set.
    two = Battery(9.0, 2.4, 2.4, 0.93, 0.93, eta_out_bands=bands, sets=2)
    assert two.eta_at(False, 0.5, 0.25) == 0.88
    # Delivering 300 W for a quarter costs the battery 0.075 / 0.80 kWh.
    r = step(Slot(0.25, 0.3, 0.1, 0.075, 0.0), bat, 5.0, Action.DELIVER)
    assert r.energy_after == pytest.approx(5.0 - 0.075 / 0.80, abs=1e-6)


def _empty_buffer_case(drain_kw: float) -> tuple[float, float]:
    """6-12 (OPDRACHT-planner-buffer-bijvullen-laat): the buffer is empty at 21:30. Tonight is cheap
    (€ 0.343) and certain, tomorrow evening dear (€ 0.451), the end of the horizon € 0.366.
    Returns kWh charged tonight and at the end of the horizon."""
    slots = (
        [Slot(0.25, 0.343, 0.0, 0.1, 0.0)] * 6
        + [Slot(0.25, 0.42, 0.0, 0.1, 0.0)] * 67
        + [Slot(0.25, 0.451, 0.0, 0.15, 0.0)] * 19
        + [Slot(0.25, 0.366, 0.0, 0.12, 0.0)] * 9
    )
    battery = Battery(9.94, 2.4, 2.4, 0.93, 0.93, reserve_kwh=1.1, drain_kw=drain_kw)
    cfg = PlannerSettings(grid_charge_cost=0.01, charge_start_cost=0.02, wear_cost=0.01, buffer_release_hours=8, load_margin=0.05)
    steps = plan(slots, battery, 0.0, cfg, previous=Action.HOLD).steps
    return sum(s.grid_charged for s in steps[:6]), sum(s.grid_charged for s in steps[-9:])


def test_the_sets_own_use_does_not_push_the_buffer_refill_to_the_end() -> None:
    """Before: the own use (10.8 W) of a refilled buffer cost € 1.19/kWh at the end of the horizon,
    while an empty battery used nothing; the plan kept the buffer empty for 24 h, refilled it at the
    end of the horizon and dropped the night charging."""
    assert _empty_buffer_case(0.0) == (pytest.approx(3.6, abs=0.05), pytest.approx(0.0, abs=0.05))
    tonight, end = _empty_buffer_case(0.0108)
    assert tonight == pytest.approx(3.6, abs=0.05)  # as without own use
    assert end == pytest.approx(0.0, abs=0.05)  # no refill at the end
