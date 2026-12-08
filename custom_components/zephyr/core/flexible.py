"""Flexible loads: an amount of energy before a deadline (SPEC-zephyr-control Z2).

An EV charger, a heat-pump buffer or a boiler needs X kWh before a time, at a power between a
minimum and a maximum, in steps. ZEPHYR places it in the cheapest quarters (the solar left over
counts at the export price it would not earn), within the grid limits left after the house, and
adds it to the horizon as a load the battery does not feed (as an air conditioner, B41). The
battery plan then sees the grid room that is left and does not charge above the limit at the
same time.

Pure Python.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any, Final

from .forecast_plan import QUARTER, HorizonSlot
from .planner import GridLimit

ANY: Final = "any"
SOLAR_ONLY: Final = "solar_only"
SOURCES: Final = (ANY, SOLAR_ONLY)
REACHED_KWH: Final = 0.01
HOLD_SAVING_EUR: Final = 0.05
"""A run that has started moves only for at least this much less cost (SPEC-zephyr-control §4.2.4)."""
HOURS: Final = QUARTER.total_seconds() / 3600


@dataclass(frozen=True, slots=True)
class FlexRequest:
    """What a flexible load needs (``zephyr.plan_flexible``)."""

    load: str
    energy_kwh: float
    deadline: datetime
    max_w: float
    min_w: float = 0.0
    earliest: datetime | None = None
    step_w: float = 0.0
    interruptible: bool = True
    min_block_min: int = 15
    source: str = ANY

    def as_dict(self) -> dict[str, Any]:
        return {
            "load": self.load,
            "energy_kwh": self.energy_kwh,
            "deadline": self.deadline.isoformat(),
            "max_w": self.max_w,
            "min_w": self.min_w,
            "earliest": self.earliest.isoformat() if self.earliest else None,
            "step_w": self.step_w,
            "interruptible": self.interruptible,
            "min_block_min": self.min_block_min,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FlexRequest:
        return cls(
            load=str(data["load"]),
            energy_kwh=float(data["energy_kwh"]),
            deadline=datetime.fromisoformat(str(data["deadline"])),
            max_w=float(data["max_w"]),
            min_w=float(data.get("min_w") or 0.0),
            earliest=datetime.fromisoformat(str(data["earliest"])) if data.get("earliest") else None,
            step_w=float(data.get("step_w") or 0.0),
            interruptible=bool(data.get("interruptible", True)),
            min_block_min=int(data.get("min_block_min") or 15),
            source=str(data.get("source") or ANY),
        )


@dataclass(slots=True)
class FlexPlan:
    """Where a flexible load runs: kWh per quarter, as blocks, with what it costs."""

    load: str
    need_kwh: float
    quarters: dict[datetime, float] = field(default_factory=dict)
    cost: float = 0.0

    @property
    def kwh(self) -> float:
        return sum(self.quarters.values())

    @property
    def reachable(self) -> bool:
        return self.kwh >= self.need_kwh - REACHED_KWH

    def blocks(self) -> list[dict[str, Any]]:
        """Consecutive quarters at the same power as one block."""
        out: list[dict[str, Any]] = []
        for start in sorted(self.quarters):
            power = round(self.quarters[start] / HOURS * 1000)
            last = out[-1] if out else None
            if last is not None and last["_end"] == start and last["power_w"] == power:
                last["_end"] = start + QUARTER
                continue
            out.append({"_start": start, "_end": start + QUARTER, "power_w": power})
        return [{"start": b["_start"].isoformat(), "end": b["_end"].isoformat(), "power_w": b["power_w"]} for b in out]

    def power_at(self, moment: datetime) -> float:
        """Planned W in the quarter of ``moment`` (0 outside the blocks)."""
        start = moment.replace(minute=moment.minute - moment.minute % 15, second=0, microsecond=0)
        return self.quarters.get(start, 0.0) / HOURS * 1000

    def as_dict(self) -> dict[str, Any]:
        return {
            "load": self.load,
            "blocks": self.blocks(),
            "kwh": round(self.kwh, 3),
            "need_kwh": round(self.need_kwh, 3),
            "cost": round(self.cost, 2),
            "reachable": self.reachable,
        }


@dataclass(frozen=True, slots=True)
class _Quarter:
    start: datetime
    kw: float
    """What the load may draw in this quarter (0: not available)."""
    hours: float
    """The part of the quarter still ahead."""
    solar_left_kwh: float
    buy: float
    sell: float

    def cost(self, kwh: float) -> float:
        """The solar left over first (it would earn the export price), the rest from the grid."""
        own = min(kwh, self.solar_left_kwh)
        return own * self.sell + (kwh - own) * self.buy

    @property
    def full_kwh(self) -> float:
        return self.kw * self.hours


def room_kw(slot: HorizonSlot, limits: Sequence[GridLimit]) -> float:
    """kW the grid limits leave for the load after the house (spread over the phases like the house)."""
    house_kw = (slot.load_kwh + slot.excluded_kwh) / HOURS
    room = math.inf
    for limit in limits:
        share = limit.house_share if limit.house_share > 0 else 1.0
        room = min(room, limit.kw / share - house_kw)
    return max(room, 0.0)


def _quarters(slots: Sequence[HorizonSlot], req: FlexRequest, limits: Sequence[GridLimit], now: datetime) -> list[_Quarter]:
    begin = max(req.earliest or now, now)
    out: list[_Quarter] = []
    for slot in slots:
        end = slot.start + QUARTER
        if end <= begin or slot.start >= req.deadline:
            continue
        ahead = (min(end, req.deadline) - max(slot.start, begin)).total_seconds() / 3600
        if ahead <= 0:
            continue
        solar_left = max(0.0, slot.solar_kwh - slot.load_kwh - slot.excluded_kwh)
        kw = min(req.max_w / 1000, room_kw(slot, limits))
        if req.source == SOLAR_ONLY:
            kw = min(kw, solar_left / ahead)
        if req.step_w > 0:
            steps = math.floor((kw * 1000 - req.min_w) / req.step_w + 1e-9) if kw * 1000 >= req.min_w else -1
            kw = (req.min_w + steps * req.step_w) / 1000 if steps >= 0 else 0.0
        if kw * 1000 < max(req.min_w, 1.0):
            kw = 0.0
        out.append(_Quarter(slot.start, kw, ahead, solar_left, slot.buy, slot.sell))
    return out


def _windows(quarters: Sequence[_Quarter], length: int) -> list[tuple[float, int]]:
    """(cost per kWh, first index) of every run of ``length`` consecutive usable quarters."""
    out: list[tuple[float, int]] = []
    for i in range(len(quarters) - length + 1):
        run = quarters[i : i + length]
        if any(q.kw <= 0 for q in run) or any(b.start - a.start != QUARTER for a, b in itertools.pairwise(run)):
            continue
        kwh = sum(q.full_kwh for q in run)
        if kwh > 0:
            out.append((sum(q.cost(q.full_kwh) for q in run) / kwh, i))
    return sorted(out)


def place_flexible(
    slots: Sequence[HorizonSlot], req: FlexRequest, limits: Sequence[GridLimit], now: datetime, previous: FlexPlan | None = None
) -> FlexPlan:
    """The cheapest quarters for ``req`` before its deadline.

    Interruptible: the cheapest runs of at least ``min_block_min`` (no start-stop each quarter),
    until the energy is there; the last run only as long and as strong as still needed. Not
    interruptible: one run, the cheapest window that is long enough. What cannot be reached
    before the deadline is planned as far as it goes (``reachable`` false).

    ``previous``: the plan of before. A run of it that has started (the quarter of ``now`` is in
    it) goes on to its end, unless a fresh plan costs at least ``HOLD_SAVING_EUR`` less and
    reaches as much; a run that may not be interrupted always goes on."""
    quarters = _quarters(slots, req, limits, now) if req.energy_kwh > 0 and req.max_w > 0 else []
    fresh = _place(quarters, req, {})
    held_run = _running(previous, quarters, now) if previous is not None else {}
    if not held_run:
        return fresh
    held = _place(quarters, req, held_run)
    if req.interruptible and fresh.cost + HOLD_SAVING_EUR <= held.cost and fresh.kwh >= held.kwh - REACHED_KWH:
        return fresh
    return held


def _running(previous: FlexPlan, quarters: Sequence[_Quarter], now: datetime) -> dict[datetime, float]:
    """The run of ``previous`` that ``now`` is in: from this quarter to its end, at its power
    (as far as the quarter still allows)."""
    here = now.replace(minute=now.minute - now.minute % 15, second=0, microsecond=0)
    if here not in previous.quarters:
        return {}
    by_start = {q.start: q for q in quarters}
    out: dict[datetime, float] = {}
    start = here
    while start in previous.quarters and start in by_start:
        q = by_start[start]
        kw = min(previous.quarters[start] / HOURS, q.kw)
        if kw <= 0:
            break
        out[start] = kw * q.hours
        start += QUARTER
    return out


def _place(quarters: Sequence[_Quarter], req: FlexRequest, fixed: Mapping[datetime, float]) -> FlexPlan:
    plan = FlexPlan(req.load, max(req.energy_kwh, 0.0))
    if not quarters:
        return plan
    need = req.energy_kwh
    by_start = {q.start: q for q in quarters}
    for start, kwh in fixed.items():  # a running run first
        kwh = min(kwh, max(need - plan.kwh, 0.0)) if req.interruptible else kwh
        if kwh > 0:
            plan.quarters[start] = kwh
            plan.cost += by_start[start].cost(kwh)
    if plan.kwh >= need - REACHED_KWH:
        return plan
    if not req.interruptible:
        if fixed:
            return plan  # the run goes on as it is; no second run
        full = max((q.full_kwh for q in quarters if q.kw > 0), default=0.0)
        length = max(1, math.ceil(need / full - 1e-9)) if full > 0 else 1
        while length > 0:
            windows = _windows(quarters, length)
            if windows:
                _fill(plan, quarters[windows[0][1] : windows[0][1] + length], need, req)
                return plan
            length -= 1  # not that long a window before the deadline: the longest there is
        return plan
    block = max(1, math.ceil(req.min_block_min / 15))
    taken: set[int] = {i for i, q in enumerate(quarters) if q.start in fixed}
    for length in (block, 1):  # with too few long runs left, single quarters for the rest
        for _cost, first in _windows(quarters, length):
            if plan.kwh >= need - REACHED_KWH:
                return plan
            idx = range(first, first + length)
            if any(i in taken for i in idx):
                continue
            taken.update(idx)
            _fill(plan, [quarters[i] for i in idx], need - plan.kwh, req)
    return plan


def _fill(plan: FlexPlan, run: Sequence[_Quarter], need: float, req: FlexRequest) -> None:
    """Put a run in the plan, at full power while needed; the last part lower (not below the
    minimum), or shorter from its most expensive end."""
    full = sum(q.full_kwh for q in run)
    if full <= need:
        for q in run:
            plan.quarters[q.start] = q.full_kwh
            plan.cost += q.cost(q.full_kwh)
        return
    scale = need / full
    if all(q.kw * scale * 1000 >= req.min_w for q in run):
        for q in run:
            kwh = q.full_kwh * scale
            plan.quarters[q.start] = kwh
            plan.cost += q.cost(kwh)
        return
    # Lower power is under the minimum: full power in the cheapest quarters of the run.
    left = need
    for q in sorted(run, key=lambda q: q.cost(q.full_kwh) / q.full_kwh):
        if left <= REACHED_KWH:
            break
        kwh = min(q.full_kwh, max(left, req.min_w / 1000 * q.hours))
        plan.quarters[q.start] = kwh
        plan.cost += q.cost(kwh)
        left -= kwh


def with_flexible(slots: Sequence[HorizonSlot], plan: FlexPlan) -> list[HorizonSlot]:
    """The horizon with the flexible load added as a load the battery does not feed."""
    if not plan.quarters:
        return list(slots)
    return [replace(s, excluded_kwh=s.excluded_kwh + plan.quarters[s.start]) if s.start in plan.quarters else s for s in slots]


def place_all(
    slots: Sequence[HorizonSlot],
    requests: Sequence[FlexRequest],
    limits: Sequence[GridLimit],
    now: datetime,
    previous: Mapping[str, FlexPlan] | None = None,
) -> tuple[list[HorizonSlot], dict[str, FlexPlan]]:
    """All flexible loads, the earliest deadline first; each sees the room the ones before it left.
    ``previous``: the plans of before, so a run that has started goes on (``place_flexible``)."""
    plans: dict[str, FlexPlan] = {}
    out = list(slots)
    for req in sorted(requests, key=lambda r: r.deadline):
        plan = place_flexible(out, req, limits, now, (previous or {}).get(req.load))
        plans[req.load] = plan
        out = with_flexible(out, plan)
    return out, plans


def expired(req: FlexRequest, now: datetime) -> bool:
    return req.deadline <= now - timedelta(minutes=1)
