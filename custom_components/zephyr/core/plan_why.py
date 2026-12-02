"""Why this plan: per block a reason with numbers, and a few notes for the whole plan.

OPDRACHT-waarom-dit-plan (UI chat, 2-12). The panel makes the sentences (nl/en); this module only
gives codes and numbers. It explains the plan, it does not change it.

The numbers come from the plan itself, by following the energy through the battery first in,
first out: every kWh charged (from the grid or the sun) is a lot with its cost per kWh in the
battery; every kWh delivered takes from the oldest lot. So a charge block knows which later
quarters it feeds, at what price, and what it gains; a delivering block knows what its energy
cost. Energy already in the battery at the start has no known cost.

``cost_in_battery`` is per kWh as it comes out again (AC): charge price / (η_in × η_out) + wear.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
from datetime import timedelta, tzinfo
from typing import Any, Final

from .forecast_plan import Block, PlanOutcome, excluded_import_kwh
from .planner import Action, PlannerSettings

EPS_KWH: Final = 0.01
SOLAR_BLOCK_KWH: Final = 0.1
"""A hold block with at least this much sun into the battery is a solar charge (``charge_solar``)."""
QUARTER: Final = timedelta(minutes=15)
FULL_MARGIN: Final = 1.0
"""%-points below max_SOC that still count as full."""


@dataclass(slots=True)
class _Lot:
    dc_kwh: float
    cost_dc: float | None
    """€ per kWh in the battery (DC); None = energy of before the horizon."""
    block: int | None
    """Index of the charge block it came from (None: the sun outside a block, or the start)."""


@dataclass(slots=True)
class _Fed:
    slot: int
    ac_kwh: float
    price: float
    cost_dc: float | None


def explain(outcome: PlanOutcome, settings: PlannerSettings, tz: tzinfo, indicative: bool = False) -> None:
    """Fill ``why`` on every block and ``outcome.why_notes``. ``indicative``: the price forecast
    counts in the plan (*meerekenen*), so indicative blocks are explained too."""
    bat = outcome.battery
    if bat is None or not outcome.slots:
        return
    eta_in, eta_out = max(bat.eta_in, 0.5), max(bat.eta_out, 0.5)
    usable = bat.capacity_kwh * max(bat.max_soc - bat.min_soc, 0.0) / 100
    reserve = bat.reserve_kwh
    slots, steps, actions = outcome.slots, outcome.plan.steps, outcome.plan.actions
    index = _block_index(outcome)

    def soc(energy: float) -> float:
        return round(bat.min_soc + energy / bat.capacity_kwh * 100, 1) if bat.capacity_kwh > 0 else bat.min_soc

    # Follow the energy (FIFO).
    lots: deque[_Lot] = deque()
    start = outcome.energy[0] if outcome.energy else 0.0
    if start > EPS_KWH:
        lots.append(_Lot(start, None, None))
    fed: dict[int, list[_Fed]] = {}  # charge block -> what it fed
    used: dict[int, list[_Fed]] = {}  # delivering block -> the lots it used
    for i, (slot, st) in enumerate(zip(slots, steps, strict=False)):
        b = index[i]
        if st.charged > EPS_KWH:
            grid, sun = st.grid_charged, max(st.charged - st.grid_charged, 0.0)
            source = b if b is not None and actions[i] is Action.CHARGE else None
            if grid > EPS_KWH:
                lots.append(_Lot(grid * eta_in, slot.buy / eta_in, source))
            if sun > EPS_KWH:
                lots.append(_Lot(sun * eta_in, max(slot.sell, 0.0) / eta_in, source))
        if st.delivered > EPS_KWH:
            price = slot.sell if actions[i] is Action.EXPORT else slot.buy
            need = st.delivered / eta_out
            while need > 1e-9 and lots:
                lot = lots[0]
                take = min(lot.dc_kwh, need)
                part = _Fed(i, take * eta_out, price, lot.cost_dc)
                if lot.block is not None:
                    fed.setdefault(lot.block, []).append(part)
                if b is not None:
                    used.setdefault(b, []).append(part)
                lot.dc_kwh -= take
                need -= take
                if lot.dc_kwh <= 1e-9:
                    lots.popleft()

    wear = settings.wear_cost
    new_blocks: list[Block] = []
    for n, block in enumerate(outcome.blocks):
        first, last = _span(index, n)
        energy_start = outcome.energy[first] if first < len(outcome.energy) else 0.0
        energy_end = steps[last].energy_after if last < len(steps) else energy_start
        soc_end = soc(energy_end)
        full = soc_end >= bat.max_soc - FULL_MARGIN or energy_end >= usable - EPS_KWH
        why: dict[str, Any]
        if block.action is Action.CHARGE:
            parts = fed.get(n, [])
            why = {"code": "charge_grid", "cost_in_battery": _money(block.price / (eta_in * eta_out) + wear)}
            if parts:
                ac = sum(p.ac_kwh for p in parts)
                why["value_later"] = _money(sum(p.price * p.ac_kwh for p in parts) / ac)
                why["later_from"] = slots[parts[0].slot].start.isoformat()
                why["later_to"] = (slots[parts[-1].slot].start + QUARTER).isoformat()
                peak = max(parts, key=lambda p: p.price)
                why["peak"] = {"start": slots[peak.slot].start.isoformat(), "price": _money(peak.price)}
                why["gain"] = _money(sum(p.ac_kwh * p.price - p.ac_kwh / eta_out * (p.cost_dc or 0.0) - p.ac_kwh * wear for p in parts))
            why["limit"] = "full" if full else "enough"
            if not full:
                # OPDRACHT-waarom-zon: grid charging stops early because the sun fills the battery later.
                sun_later = _solar_later(outcome, last)
                if sun_later >= SOLAR_BLOCK_KWH:
                    why["limit"] = "solar"
                    why["solar_kwh_later"] = round(sun_later, 2)
            why["soc_end"] = soc_end
        elif block.action is Action.HOLD_EXPORT:
            why = {"code": "hold_export", "value_later": _money(block.price)}
        elif block.action is Action.HOLD:
            why = _hold_why(outcome, n, first, last, energy_start, reserve, soc_end, full, settings, slots)
        else:  # N, X
            parts = used.get(n, [])
            known = [p for p in parts if p.cost_dc is not None]
            why = {"code": "deliver" if block.action is Action.DELIVER else "export"}
            if known:
                ac = sum(p.ac_kwh for p in known)
                why["cost_in_battery"] = _money(sum(p.ac_kwh / eta_out * (p.cost_dc or 0.0) for p in known) / ac + wear)
            if block.action is Action.DELIVER:
                why["value_later"] = _money(block.price)
            else:
                later = [s.buy for s in slots[last + 1 :] if not s.indicative]
                if later:
                    why["value_later"] = _money(min(later) * eta_out)
        if block.indicative and not indicative:
            why = {}  # indicative quarters only with the price forecast counting in the plan
        new_blocks.append(replace(block, why=why or None))
    outcome.blocks = new_blocks
    outcome.why_notes = _notes(outcome, settings, tz, soc, usable, reserve, eta_in, eta_out)


def _hold_why(
    outcome: PlanOutcome,
    n: int,
    first: int,
    last: int,
    energy_start: float,
    reserve: float,
    soc_end: float,
    full: bool,
    settings: PlannerSettings,
    slots: list[Any],
) -> dict[str, Any]:
    block = outcome.blocks[n]
    if first < settings.no_deliver_slots:
        return {"code": "hold_calibration"}
    if block.solar_kwh >= SOLAR_BLOCK_KWH:
        return {"code": "charge_solar", "soc_end": soc_end, "limit": "full" if full else "enough"}
    later = outcome.blocks[n + 1 :]
    if energy_start <= reserve + EPS_KWH:
        cheaper = next((b for b in later if b.action is Action.CHARGE and b.price < block.price), None)
        if cheaper is not None:
            return {"code": "hold_wait_cheaper", "wait_for": {"start": cheaper.start.isoformat(), "price": _money(cheaper.price)}}
        return {"code": "hold_empty"}
    delivering = [b for b in later if b.action is Action.DELIVER and not b.indicative]
    if not delivering:
        # Nothing later pays more than keeping it (e.g. a flat price): full or not.
        return {"code": "hold_full"} if full else {"code": "hold_no_gain"}
    nxt = delivering[0]
    peak_slot = max(
        (s for s in slots[last + 1 :] if not s.indicative and nxt.start <= s.start < delivering[-1].end),
        key=lambda s: s.buy,
        default=None,
    )
    kwh = sum(b.kwh for b in delivering) or 1.0
    why: dict[str, Any] = {
        "code": "hold_for_later",
        "value_later": _money(sum(b.price * b.kwh for b in delivering) / kwh),
        "later_from": nxt.start.isoformat(),
    }
    if peak_slot is not None:
        why["peak"] = {"start": peak_slot.start.isoformat(), "price": _money(peak_slot.buy)}
    return why


def _notes(
    outcome: PlanOutcome,
    settings: PlannerSettings,
    tz: tzinfo,
    soc: Any,
    usable: float,
    reserve: float,
    eta_in: float,
    eta_out: float,
) -> list[dict[str, Any]]:
    bat = outcome.battery
    assert bat is not None
    slots, steps = outcome.slots, outcome.plan.steps
    notes: list[dict[str, Any]] = []
    charges = [(n, b) for n, b in enumerate(outcome.blocks) if b.action is Action.CHARGE and not b.indicative]
    for _, b in charges:
        if b.why and b.why.get("limit") == "full":
            notes.append({"code": "limit_full", "at": b.end.isoformat(), "soc": b.why.get("soc_end")})
            break
    if charges:
        b = charges[0][1]
        before = next((s for s in reversed(slots) if s.start < b.start and not s.indicative), None)
        if before is not None and before.buy > b.price:
            notes.append({"code": "earlier_dearer", "before": b.start.isoformat(), "price": _money(before.buy)})
    else:
        notes.append({"code": "no_grid_charge", "best_gain": _money(_best_gain(slots, settings, eta_in, eta_out))})
    used = [i for i, st in enumerate(steps) if st.buffer_used > 1e-6]
    if used:
        # Bjorn 2-12: the buffer is used on an expensive stretch and refilled cheaply afterwards.
        refill = next((slots[i].start for i in range(used[-1] + 1, len(steps)) if steps[i].grid_charged > EPS_KWH), None)
        notes.append(
            {
                "code": "buffer_used",
                "from": slots[used[0]].start.isoformat(),
                "kwh": round(sum(steps[i].buffer_used for i in used) * eta_out, 2),
                "refill_at": None if refill is None else refill.isoformat(),
                "buffer_pct": bat.buffer,
                "min_soc": bat.min_soc,
            }
        )
    elif reserve > EPS_KWH:
        was_above = False
        for i, st in enumerate(steps):
            if st.energy_after > reserve + EPS_KWH:
                was_above = True
            elif was_above and st.energy_after <= reserve + EPS_KWH:
                notes.append(
                    {
                        "code": "buffer",
                        "from": (slots[i].start + QUARTER).isoformat(),
                        "buffer_pct": bat.buffer,
                        "min_soc": bat.min_soc,
                    }
                )
                break
    days: dict[str, list[float]] = {}
    for slot, st in zip(slots, steps, strict=False):
        if slot.indicative:
            continue
        day = slot.start.astimezone(tz).date().isoformat()
        net = slot.load_kwh - slot.solar_kwh
        without = (net * slot.buy if net > 0 else net * slot.sell) + excluded_import_kwh(slot) * slot.buy
        with_battery = st.cost + excluded_import_kwh(slot) * slot.buy
        totals = days.setdefault(day, [0.0, 0.0])
        totals[0] += with_battery
        totals[1] += without
    for day, (with_battery, without) in days.items():
        notes.append({"code": "day_saving", "day": day, "cost": _money(with_battery), "cost_no_battery": _money(without)})
    notes.extend(_solar_days(outcome, tz))
    return notes


def _solar_later(outcome: PlanOutcome, last: int) -> float:
    """Sun into the battery (AC) after slot ``last`` until the next grid charge or within a day."""
    total = 0.0
    steps, actions = outcome.plan.steps, outcome.plan.actions
    for i in range(last + 1, min(len(steps), last + 1 + 96)):
        if actions[i] is Action.CHARGE:
            break
        total += max(steps[i].charged - steps[i].grid_charged, 0.0)
    return total


def _solar_days(outcome: PlanOutcome, tz: tzinfo) -> list[dict[str, Any]]:
    """Per local day with a solar forecast: where the sun goes (OPDRACHT-waarom-zon)."""
    days: dict[str, list[float]] = {}
    for slot, st in zip(outcome.slots, outcome.plan.steps, strict=False):
        if slot.solar_kwh <= 0:
            continue
        day = slot.start.astimezone(tz).date().isoformat()
        totals = days.setdefault(day, [0.0, 0.0, 0.0])
        totals[0] += slot.solar_kwh
        totals[1] += max(st.charged - st.grid_charged, 0.0)
        totals[2] += min(slot.load_kwh, slot.solar_kwh)
    out = []
    for day, (kwh, battery, house) in days.items():
        battery = min(battery, kwh)
        house = min(house, kwh - battery)
        out.append(
            {
                "code": "solar_day",
                "day": day,
                "kwh": round(kwh, 2),
                "to_battery_kwh": round(battery, 2),
                "to_house_kwh": round(house, 2),
                "to_grid_kwh": round(max(kwh - battery - house, 0.0), 2),
            }
        )
    return out


def _best_gain(slots: list[Any], settings: PlannerSettings, eta_in: float, eta_out: float) -> float:
    """Best gain per kWh of charging from the grid and delivering later (negative: never pays)."""
    best = -1e9
    cheapest = None
    for s in slots:
        if s.indicative:
            continue
        if cheapest is not None:
            best = max(best, s.buy - (cheapest / (eta_in * eta_out) + settings.wear_cost + settings.grid_charge_cost))
        cheapest = s.buy if cheapest is None else min(cheapest, s.buy)
    return best if best > -1e9 else 0.0


def _block_index(outcome: PlanOutcome) -> list[int | None]:
    """Per slot the index of its block (None for a slot not in a block, e.g. a tiny N)."""
    out: list[int | None] = [None] * len(outcome.slots)
    for n, block in enumerate(outcome.blocks):
        for i, slot in enumerate(outcome.slots):
            if block.start <= slot.start < block.end:
                out[i] = n
    return out


def _span(index: list[int | None], n: int) -> tuple[int, int]:
    members = [i for i, b in enumerate(index) if b == n]
    return (members[0], members[-1]) if members else (0, 0)


def _money(value: float) -> float:
    return round(value, 4)
