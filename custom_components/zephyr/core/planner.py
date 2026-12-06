"""Planner: one action per price slot, lowest total cost over the horizon (SPEC-planner §1, §3).

Dynamic programming backwards over the slots, with the energy in the battery in
``steps`` steps (linear interpolation between them) and the previous action as
state (for the switching costs). Then a forward pass from the real energy gives
the plan. Pure Python, no Home Assistant; the HA layer and the backtest feed it.

Actions (§1):

* ``L`` charge from the grid at full power (solar surplus goes in too);
* ``H`` hold: the battery does not deliver, the house takes from the grid
  (solar surplus still goes in);
* ``N`` deliver what the house needs (zero on the meter);
* ``X`` deliver at full power, the rest to the grid (only when allowed).

Not yet in this version: calibration penalty (§3.5), PU1, PU2, PU4–PU6 (§12). PU3 (wear
cost per kWh) is a setting, off by default until the backtest justifies a value.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Final

from .battery_model import NO_THRESHOLDS, Thresholds


class Action(StrEnum):
    CHARGE = "L"
    HOLD = "H"
    DELIVER = "N"
    EXPORT = "X"
    HOLD_EXPORT = "H0"
    """Hold, and the solar surplus goes to the grid instead of into the battery (scan #8). The
    planner chooses between storing solar (H) and exporting it (H0) over the whole horizon; the
    engine only carries it out. Before, the engine judged this itself under H against the next
    delivering price only: a second captain next to the plan."""


GROUPS: Final = (Action.CHARGE, Action.HOLD, Action.DELIVER)
"""Previous-action states: X counts as N and H0 as H for the switching costs (§3.4)."""


def _group(action: Action) -> Action:
    if action is Action.EXPORT:
        return Action.DELIVER
    if action is Action.HOLD_EXPORT:
        return Action.HOLD
    return action


def solar_surplus(slot: Slot, load_margin: float = 0.0) -> float:
    """Solar left after the house in ``slot`` (kWh)."""
    return max(slot.solar_kwh - slot.load_kwh * (1 + load_margin), 0.0)


def options_for(slot: Slot, allow_export: bool, load_margin: float = 0.0) -> list[Action]:
    """Actions the planner weighs in ``slot``. X only at a positive export price; H0 only with a
    solar surplus at a positive export price (otherwise it is H, or curtailing pays more)."""
    out = [Action.CHARGE, Action.HOLD, Action.DELIVER]
    if allow_export and slot.sell > 0:
        out.append(Action.EXPORT)
    if slot.sell > 0 and solar_surplus(slot, load_margin) > MIN_SURPLUS_KWH:
        out.append(Action.HOLD_EXPORT)
    return out


MIN_SURPLUS_KWH: Final = 0.01
"""Below this surplus per quarter H0 is not offered: it would be H with another name."""


@dataclass(frozen=True, slots=True)
class Slot:
    hours: float
    """Duration (h)."""
    buy: float
    """All-in import price (€/kWh)."""
    sell: float
    """Export price (€/kWh), may be negative."""
    load_kwh: float
    """House consumption in the slot (without separately counted loads)."""
    solar_kwh: float
    reserve_free: bool = False
    """The buffer may be delivered from in this slot: a refill is cheaper soon (``buffer_release_hours``)."""
    other_import_kwh: float = 0.0
    """Grid import outside ``load_kwh`` the battery never feeds (the excluded air conditioner): it
    counts against the grid limit (``Battery.grid_limits``), not in the choice."""


@dataclass(frozen=True, slots=True)
class GridLimit:
    """A limit on the grid import (OPDRACHT-max-vermogen-en-netgrens B.6).

    ``kw``: what may be drawn on average; ``house_share``: the part of the house import that lands
    on it. One phase or a limit on the whole connection: 1. The phase of the sets on a three-phase
    connection: 1/3 of the house (spread over the phases), the grid charging in full."""

    kw: float
    house_share: float = 1.0

    def room_kwh(self, hours: float, house_import_kwh: float) -> float:
        """kWh of grid charging that fits in ``hours`` next to ``house_import_kwh``."""
        return max(self.kw * hours - house_import_kwh * self.house_share, 0.0)


@dataclass(frozen=True, slots=True)
class Battery:
    capacity_kwh: float
    """Usable energy between min_SOC (0) and max_SOC (capacity)."""
    charge_kw: float
    deliver_kw: float
    eta_in: float = 0.93
    eta_out: float = 0.93
    reserve_kwh: float = 0.0
    """Buffer (B37): the bottom part of ``capacity_kwh`` the planner never plans to deliver from.
    Charging into it is allowed; energy in it is worth more than any charge in the horizon
    (``plan``), so it is always refilled, at the cheapest moment (30-11)."""
    thresholds: Thresholds = NO_THRESHOLDS
    """The engine's thresholds (scan #7): no storing below the solar start power, no delivering
    below the minimum power, on the quarter's mean. Default none: the ideal battery."""
    grid_limits: tuple[GridLimit, ...] = ()
    """Netgrens B.6: grid charging (L) only in the room the house leaves under these limits."""
    drain_kw: float = 0.0
    """The set's own constant use (kW, battery side), in every slot and every action, also while
    holding (OPDRACHT-herstart-standby §3.2.3)."""
    eta_in_bands: tuple[tuple[float, float, float], ...] = ()
    eta_out_bands: tuple[tuple[float, float, float], ...] = ()
    """§6: measured efficiency per AC power band of one set, ``(low_w, high_w, eta)`` (T4 counters);
    empty, or a power outside them: ``eta_in``/``eta_out``."""
    sets: int = 1
    """Number of sets: a band is looked up with the power of one set (the total spread over as
    few sets as can do it)."""
    peak_kw: float | None = None
    """OPDRACHT-capaciteitstarief §4: the target of quarter peak shaving (Flanders); None: off."""
    peak_eur_per_kw: float = 0.0
    """€ a new monthly peak costs per kW above ``peak_kw`` (capacity tariff incl. VAT / 12)."""

    def eta_at(self, charging: bool, kwh: float, hours: float) -> float:
        """Efficiency at an AC energy of ``kwh`` in ``hours`` (§6, power bands)."""
        bands = self.eta_in_bands if charging else self.eta_out_bands
        default = self.eta_in if charging else self.eta_out
        if not bands or hours <= 0 or kwh <= 0:
            return default
        watts = kwh / hours * 1000
        per_set_max = (self.charge_kw if charging else self.deliver_kw) * 1000 / max(self.sets, 1)
        if per_set_max > 0 and watts > per_set_max:
            watts /= min(self.sets, -(-watts // per_set_max))
        return next((eta for low, high, eta in bands if low <= watts < high), default)


BUFFER_MARGIN = 0.15
"""€/kWh above the dearest charge in the horizon: the buffer always wins a refill (B37, 30-11)."""
BUFFER_RELEASE_MARGIN = 0.05
"""€/kWh the buffer must win at least before the plan delivers from it (2-12)."""


@dataclass(frozen=True, slots=True)
class PlannerSettings:
    steps: int = 40
    charge_start_cost: float = 0.02
    hold_start_cost: float = 0.005
    allow_export: bool = False
    """Action X (B12: off by default)."""
    load_margin: float = 0.0
    """Plan with this share more consumption when choosing (not in the costs)."""
    calibration_penalty: float = 0.0
    """€ when the horizon never reaches a full battery (SPEC-planner §3.5); 0 = no calibration due."""
    wear_cost: float = 0.0
    """€ per kWh delivered by the battery (PU3): weighs wear in the choice, not in the grid costs.
    Keeps the planner from cycling the battery for a few cents (especially with X)."""
    grid_charge_cost: float = 0.0
    """€ per kWh charged from the grid (L), in the choice only: grid charging must win at least
    this much per kWh. Keeps the planner from buying at an expensive moment for a cent of gain
    that rests on a forecast (e.g. topping up before the sun to export the solar with a bonus)."""
    no_deliver_slots: int = 0
    """The first slots in which the battery may not deliver (N, X): the calibration rest at 100 %
    (scan #9). The engine blocks delivering then; without this the plan counted on it."""
    buffer_release_hours: float = 0.0
    """2-12: the buffer may be delivered from when, within this many hours, the grid is cheap
    enough to refill it with a gain (price now > cheapest refill / (η_in × η_out) + margin). The
    plan still refills it before the end of the horizon. 0 = never (the buffer is kept, B37)."""
    curtail: bool = False
    """Surplus solar is curtailed when the export price is negative (the inverter is limited, by
    ZEPHYR or another system). Without that the surplus is exported and pays the negative price,
    so the planner makes room in the battery before such hours."""


@dataclass(frozen=True, slots=True)
class Step:
    """The result of one action in one slot."""

    energy_after: float
    grid_import: float
    grid_export: float
    cost: float
    charged: float
    """kWh into the battery (AC side)."""
    delivered: float
    """kWh out of the battery (AC side)."""
    grid_charged: float = 0.0
    """kWh from the grid into the battery (L, AC side)."""
    spill: float = 0.0
    """Solar surplus that fits neither the house nor the battery (exported, or curtailed at a negative price)."""
    buffer_used: float = 0.0
    """Energy taken from the buffer in this slot (kWh in the battery; only in a ``reserve_free`` slot)."""
    drain_short: float = 0.0
    """The set's own use that found the battery empty (kWh): it still happens (below min_SOC or
    from the grid), so the plan values it like any kWh at the bottom (OPDRACHT-planner-buffer-bijvullen-laat)."""


def step(slot: Slot, battery: Battery, energy: float, action: Action, load_margin: float = 0.0, curtail: bool = False) -> Step:
    """Energy flows and cost of ``action`` in ``slot`` from ``energy`` (§3.2)."""
    load = slot.load_kwh * (1 + load_margin)
    direct = min(load, slot.solar_kwh)
    need = load - direct
    surplus = slot.solar_kwh - direct
    # Solar surplus goes into the battery first; what does not fit is exported.
    room = battery.capacity_kwh - energy
    # The set charges at most charge_kw in total, solar and grid together (closed-loop backtest 1-12).
    max_in = battery.charge_kw * slot.hours
    share = 1.0 if action is Action.CHARGE else battery.thresholds.stored_share(surplus, slot.hours)
    eta_in = battery.eta_at(True, min(surplus * share, max_in), slot.hours)
    into = min(surplus * share, room / eta_in, max_in) if room > 0 and action is not Action.HOLD_EXPORT else 0.0
    s1 = energy + into * eta_in
    spill = surplus - into
    charged, delivered, grid_charged = into, 0.0, 0.0
    imp, exp = need, spill
    if action is Action.CHARGE:
        # §6: the grid part charges at the set's total power (solar and grid together).
        eta_in = battery.eta_at(True, max_in, slot.hours)
        extra = min(max_in - into, (battery.capacity_kwh - s1) / eta_in)
        for limit in battery.grid_limits:
            # B.6: not more than the house leaves under the grid limit (else the guard steps in).
            extra = min(extra, limit.room_kwh(slot.hours, need + slot.other_import_kwh))
        extra = max(extra, 0.0)
        s1 += extra * eta_in
        imp += extra
        charged += extra
        grid_charged = extra
    floor = 0.0 if slot.reserve_free else battery.reserve_kwh
    before = s1
    if action is Action.DELIVER:
        eta_out = battery.eta_at(False, min(need, battery.deliver_kw * slot.hours), slot.hours)
        out = min(need, max(s1 - floor, 0.0) * eta_out, battery.deliver_kw * slot.hours)
        out *= battery.thresholds.delivered_share(need, slot.hours)
        s1 -= out / eta_out
        imp -= out
        delivered = out
    elif action is Action.EXPORT:
        eta_out = battery.eta_at(False, battery.deliver_kw * slot.hours, slot.hours)
        out = min(max(s1 - floor, 0.0) * eta_out, battery.deliver_kw * slot.hours)
        s1 -= out / eta_out
        house = min(need, out)
        imp -= house
        exp += out - house
        delivered = out
    # A negative export price: surplus solar is either curtailed (earns nothing) or exported and
    # pays the negative price. Battery export (X) always pays the price it gets.
    if slot.sell >= 0 or not curtail:
        cost = imp * slot.buy - exp * slot.sell
    else:
        battery_export = exp - spill if action is Action.EXPORT else 0.0
        cost = imp * slot.buy - battery_export * slot.sell
        exp = battery_export
    drain = battery.drain_kw * slot.hours  # the set's own use (§3.2.3)
    short = max(drain - max(s1, 0.0), 0.0)
    s1 -= drain
    used = max(min(before, battery.reserve_kwh) - s1, 0.0) if slot.reserve_free else 0.0
    return Step(max(min(s1, battery.capacity_kwh), 0.0), imp, exp, cost, charged, delivered, grid_charged, spill, used, short)


@dataclass(slots=True)
class Plan:
    actions: list[Action] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    cost: float = 0.0
    """Expected net cost over the horizon (grid only, without switching costs or end value)."""


def _choice(cfg: PlannerSettings, r: Step, slot: Slot | None = None, battery: Battery | None = None) -> float:
    """Costs that only steer the choice (not in the grid costs): wear, the grid-charge threshold
    and a new monthly peak (``peak_cost``)."""
    out = cfg.wear_cost * r.delivered + cfg.grid_charge_cost * r.grid_charged + BUFFER_RELEASE_MARGIN * r.buffer_used
    if slot is not None and battery is not None:
        out += peak_cost(slot, battery, r)
    return out


def peak_cost(slot: Slot, battery: Battery, r: Step) -> float:
    """OPDRACHT-capaciteitstarief §4: € of the average grid import in ``slot`` above the target,
    at the capacity tariff per kW per month. Counted per slot: a slot above the target makes a
    new monthly peak whatever the other slots do, so every such slot must stay under it. The
    planner then keeps charge for the hours with a high use and charges from the grid only
    under the target; the regulator shaves within the quarter."""
    if battery.peak_kw is None or battery.peak_eur_per_kw <= 0 or slot.hours <= 0:
        return 0.0
    kw = (r.grid_import + slot.other_import_kwh) / slot.hours
    return max(kw - battery.peak_kw, 0.0) * battery.peak_eur_per_kw


def _interp(values: list[float], energy: float, capacity: float, n: int) -> float:
    if capacity <= 0:
        return values[0]
    x = max(0.0, min(energy / capacity * n, float(n)))
    i = min(int(x), n - 1)
    frac = x - i
    return values[i] * (1 - frac) + values[i + 1] * frac


def release_buffer(slots: Sequence[Slot], battery: Battery, cfg: PlannerSettings) -> list[Slot]:
    """Mark the slots in which the buffer may be delivered from (2-12): within
    ``buffer_release_hours`` the grid is cheap enough to refill it with a gain."""
    out = list(slots)
    if cfg.buffer_release_hours <= 0 or battery.reserve_kwh <= 0:
        return out
    eta = max(battery.eta_in * battery.eta_out, 0.25)
    for t, slot in enumerate(out):
        window, hours = [], 0.0
        for later in out[t + 1 :]:
            if hours >= cfg.buffer_release_hours:
                break
            window.append(later.buy)
            hours += later.hours
        if window and slot.buy > (min(window) + cfg.grid_charge_cost) / eta + cfg.wear_cost + BUFFER_RELEASE_MARGIN:
            out[t] = replace(slot, reserve_free=True)
    return out


def plan(
    slots: Sequence[Slot],
    battery: Battery,
    energy_now: float,
    settings: PlannerSettings | None = None,
    previous: Action = Action.DELIVER,
) -> Plan:
    """The cheapest action per slot from ``energy_now`` (kWh above min_SOC)."""
    cfg = settings or PlannerSettings()
    n = cfg.steps
    cap = battery.capacity_kwh
    if not slots:
        return Plan()
    slots = release_buffer(slots, battery, cfg)
    grid = [cap * i / n for i in range(n + 1)]
    # End value: what is left is worth the cheapest price in the horizon (§3.3).
    end_price = min(s.buy for s in slots) * (1.0 if cfg.allow_export else battery.eta_out)
    # B37, 30-11: the buffer is a safety stock that is always refilled within the horizon,
    # at the cheapest moment (solar first). Its energy is worth more than charging it can cost
    # anywhere in the horizon, so the plan charges the buffer on top of what it would charge anyway.
    reserve = min(battery.reserve_kwh, cap)
    reserve_price = (max(s.buy for s in slots) + cfg.grid_charge_cost) / max(battery.eta_in, 0.5) + BUFFER_MARGIN

    def end_value(e: float) -> float:
        return -(min(e, reserve) * reserve_price + max(e - reserve, 0.0) * end_price)

    # 6-12: the set's own use goes on when the battery is empty. Without a price for it an empty
    # buffer looked free and a full one cost its own use at ``reserve_price``, so the plan kept the
    # buffer empty until the end of the horizon (and dropped the night charging). Its own use at
    # the bottom now costs what a kWh at the bottom is worth, full or empty alike.
    bottom_price = reserve_price if reserve > 0 else end_price

    # §3.5: a second layer for "the battery was full somewhere in the horizon"; without it the
    # calibration penalty is paid at the end. Without a penalty one layer is enough.
    calibrate = cfg.calibration_penalty > 0
    full_at = cap - max(cap * 1e-6, 0.005)
    layers = (False, True) if calibrate else (True,)
    future: dict[bool, dict[Action, list[float]]] = {
        done: {g: [end_value(e) + (0.0 if done else cfg.calibration_penalty) for e in grid] for g in GROUPS} for done in layers
    }

    def switch(prev: Action, action: Action) -> float:
        if action is Action.CHARGE and prev is not Action.CHARGE:
            return cfg.charge_start_cost
        if action is Action.HOLD and prev is not Action.HOLD:
            return cfg.hold_start_cost
        return 0.0

    def reached(done: bool, energy: float) -> bool:
        return done or not calibrate or energy >= full_at

    def allowed(t: int, slot: Slot) -> list[Action]:
        out = options_for(slot, cfg.allow_export, cfg.load_margin)
        if t < cfg.no_deliver_slots:
            out = [a for a in out if a not in (Action.DELIVER, Action.EXPORT)]
        return out

    tables: list[dict[bool, dict[Action, list[float]]]] = [future]
    for t_back, slot in enumerate(reversed(slots)):
        options = allowed(len(slots) - 1 - t_back, slot)
        current: dict[bool, dict[Action, list[float]]] = {}
        for done in layers:
            # Per energy step: cost + value after, per action (independent of the previous action).
            after: list[list[tuple[Action, float]]] = []
            for e in grid:
                row = []
                for a in options:
                    r = step(slot, battery, e, a, cfg.load_margin, cfg.curtail)
                    later = future[reached(done, r.energy_after)][_group(a)]
                    row.append(
                        (a, r.cost + _choice(cfg, r, slot, battery) + r.drain_short * bottom_price + _interp(later, r.energy_after, cap, n))
                    )
                after.append(row)
            current[done] = {prev: [min(v + switch(prev, a) for a, v in row) for row in after] for prev in GROUPS}
        tables.append(current)
        future = current
    tables.reverse()  # tables[t] = value from slot t onwards; tables[len] = end value

    result = Plan()
    energy, prev = energy_now, _group(previous)
    done = reached(False, energy_now)
    for t, slot in enumerate(slots):
        options = allowed(t, slot)
        best: tuple[float, Action, Step] | None = None
        for a in options:
            r = step(slot, battery, energy, a, cfg.load_margin, cfg.curtail)
            later = tables[t + 1][reached(done, r.energy_after)][_group(a)]
            total = (
                r.cost
                + _choice(cfg, r, slot, battery)
                + r.drain_short * bottom_price
                + switch(prev, a)
                + _interp(later, r.energy_after, cap, n)
            )
            if best is None or total < best[0] - 1e-12:
                best = (total, a, r)
        assert best is not None
        _, a, r = best
        # The real costs use the real load (the margin only steers the choice).
        real = step(slot, battery, energy, a, curtail=cfg.curtail) if cfg.load_margin else r
        result.actions.append(a)
        result.steps.append(real)
        result.cost += real.cost
        energy, prev = real.energy_after, _group(a)
        done = reached(done, energy)
    return result
