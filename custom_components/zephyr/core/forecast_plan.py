"""From Home Assistant data to a plan and back (SPEC-planner §2, §4).

Pure functions around ``planner.plan``:

* **Prices** (§2.1): Nord Pool slots per start time (never per position), unit
  recognised (€/kWh, €/MWh, cents). The horizon runs per quarter from the running
  quarter to the end of tomorrow; hour prices count for all four quarters. While
  tomorrow is unknown, today's price at the same local time stands in
  (*indicative*: not in the totals). No price for the running quarter: no plan,
  state *No prices*, action N (never L or X).
* **Solar** (§2.2): Solcast half-hour detail (kW) per quarter; without a forecast
  the caller may pass yesterday's production per hour.
* **Consumption** (§2.3): a callback, normally ``LoadProfile.forecast``.
* **Output** (§4): action now, state, reason (NL/EN), blocks, key figures and a
  timeline per quarter.

Slots are counted in UTC, so days with 92 or 100 quarters come out right.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta, tzinfo
from typing import Any, Final

from .appliances import OTHER, PlannedRun, default_profile, place_runs, quarter_energy
from .battery_model import NO_THRESHOLDS, Thresholds
from .planner import Action, Battery, GridLimit, Plan, PlannerSettings, Slot, Step, plan, step
from .price_window import PriceSlot, parse_nordpool_raw
from .solar_history import ForecastPeriod, period_lengths

QUARTER: Final = timedelta(minutes=15)
MIN_BLOCK_KWH: Final = 0.1
"""Deliver blocks below this energy are left out of the block list (§4)."""
DEFAULT_LOAD_KWH_PER_HOUR: Final = 0.35
"""Consumption while nothing has been learned yet (≈ 3 000 kWh a year)."""
MIN_GRID_CHARGE_KWH: Final = 0.01
"""A planned L slot that takes less from the grid than this is shown and carried out as H."""
NEAR_LIMIT_PERCENT: Final = 0.5
"""SOC within this many %-points of min/max counts as empty/full (state only)."""


class PlanState:
    ACTIVE: Final = "active"
    NO_PRICES: Final = "no_prices"
    PRICE_RESERVE: Final = "price_reserve"
    BATTERY_EMPTY: Final = "battery_empty"
    BATTERY_FULL: Final = "battery_full"
    ALL: Final = (ACTIVE, NO_PRICES, PRICE_RESERVE, BATTERY_EMPTY, BATTERY_FULL)


ACTION_KEYS: Final[dict[Action, str]] = {
    Action.CHARGE: "charge",
    Action.HOLD: "hold",
    Action.DELIVER: "deliver",
    Action.EXPORT: "export",
    Action.HOLD_EXPORT: "hold_export",
}
"""Entity states for the actions (the letter stays available as attribute ``code``)."""


# --- prices -------------------------------------------------------------------------


def unit_factor(attributes: Mapping[str, Any]) -> float:
    """Factor from the sensor's price unit to €/kWh."""
    unit = str(attributes.get("unit") or attributes.get("unit_of_measurement") or "")
    factor = 0.001 if "MWh" in unit else 1.0
    if attributes.get("price_in_cents") is True or unit.lower().startswith(("ct", "cent", "c/")):
        factor /= 100
    return factor


def market_slots(attributes: Mapping[str, Any]) -> list[PriceSlot]:
    """Bare market prices (€/kWh) of a Nord Pool sensor (``raw_today`` + ``raw_tomorrow``), by start time."""
    factor = unit_factor(attributes)
    slots = parse_nordpool_raw(attributes.get("raw_today")) + parse_nordpool_raw(attributes.get("raw_tomorrow"))
    seen: dict[datetime, PriceSlot] = {}
    for s in slots:
        seen.setdefault(s.start, PriceSlot(s.start, s.end, s.price * factor))
    return sorted(seen.values(), key=lambda s: s.start)


def merge_reserve(source: Sequence[PriceSlot], reserve: Sequence[PriceSlot]) -> list[PriceSlot]:
    """The source's prices, with saved prices filling the gaps (§2.1: price reserve).

    Matched by time: a saved slot only counts where the source has no slot overlapping it, so
    a source that is back always wins, and prices are never moved to another day.
    """
    out = list(source)
    for slot in reserve:
        if not any(s.start < slot.end and slot.start < s.end for s in source):
            out.append(slot)
    return sorted(out, key=lambda s: s.start)


def remember(reserve: Sequence[PriceSlot], source: Sequence[PriceSlot], now: datetime) -> list[PriceSlot]:
    """Update the saved prices with the source: the source wins; slots that ended more than an hour ago go."""
    keep = now - timedelta(hours=1)
    merged = {s.start: s for s in reserve if s.end > keep}
    for s in source:
        if s.end > keep:
            merged[s.start] = s
    by_start = sorted(merged.values(), key=lambda s: s.start)
    # Drop saved slots that overlap a newer source slot of another resolution (hour ↔ quarter).
    return merge_reserve([s for s in source if s.end > keep], by_start)


def quarter_floor(moment: datetime) -> datetime:
    """Start of the quarter containing ``moment`` (aware)."""
    return moment.replace(minute=moment.minute - moment.minute % 15, second=0, microsecond=0)


def local_midnight(day_offset: int, now: datetime, tz: tzinfo) -> datetime:
    """Local midnight ``day_offset`` days after today (aware, in ``tz``)."""
    local = now.astimezone(tz)
    day = local.date() + timedelta(days=day_offset)
    return datetime(day.year, day.month, day.day, tzinfo=tz)


@dataclass(frozen=True, slots=True)
class HorizonSlot:
    start: datetime
    market: float
    buy: float
    sell: float
    load_kwh: float
    solar_kwh: float
    indicative: bool
    """Price taken from today's pattern (tomorrow not known yet)."""
    excluded_kwh: float = 0.0
    """Expected use of a load the battery may not feed (B41, the air conditioner); not in ``load_kwh``."""
    appliance_kwh: float = 0.0
    """Planned appliance runs in this quarter (B36); already in ``load_kwh``."""

    def planner_slot(self) -> Slot:
        return Slot(
            QUARTER.total_seconds() / 3600,
            self.buy,
            self.sell,
            self.load_kwh,
            solar_for_planner(self),
            other_import_kwh=excluded_import_kwh(self),
        )


def grid_limits_for(
    main_fuse_a: float,
    margin_pct: float,
    three_phases: bool,
    max_import_w: float | None,
    volts: float = 230.0,
    peak_kw: float | None = None,
) -> tuple[GridLimit, ...]:
    """The limits the planner charges under (B.6), as the grid guard sees them.

    Main fuse × margin per phase: on one phase the whole house counts; on three phases the sets'
    phase gets a third of the house. The maximum grid import (W) counts on the whole connection.
    ``peak_kw``: the target of quarter peak shaving (OPDRACHT-capaciteitstarief §4): charging from
    the grid plus the house stays under it, on the whole connection."""
    phase = GridLimit(main_fuse_a * margin_pct / 100 * volts / 1000, 1 / 3 if three_phases else 1.0)
    limits = [phase]
    if max_import_w is not None and max_import_w > 0:
        limits.append(GridLimit(max_import_w / 1000))
    if peak_kw is not None and peak_kw > 0:
        limits.append(GridLimit(peak_kw))
    return tuple(limits)


def excluded_import_kwh(slot: HorizonSlot) -> float:
    """kWh of the excluded load (B41) that comes from the grid in ``slot``: what the solar left
    over after the rest of the house does not cover. The battery never feeds it, so it is the
    same for every action; the planner leaves it out of its choice, but the grid import and
    the cost shown must include it (OPDRACHT-zonneladen-airco §2)."""
    if slot.excluded_kwh <= 0:
        return 0.0
    return max(0.0, slot.excluded_kwh - max(0.0, slot.solar_kwh - slot.load_kwh))


def netted_kwh(slot: HorizonSlot, st: Step) -> float:
    """Scan #18: kWh of the excluded load that the meter nets with the plan's export (X, H0):
    it is not imported at the buy price, it is export not paid at the sell price."""
    return min(excluded_import_kwh(slot), st.grid_export)


def slot_import_kwh(slot: HorizonSlot, st: Step) -> float:
    """Grid import of the plan in ``slot``, with the excluded load (less what the export covers)."""
    return st.grid_import + excluded_import_kwh(slot) - netted_kwh(slot, st)


def slot_export_kwh(slot: HorizonSlot, st: Step) -> float:
    """Grid export of the plan in ``slot`` after the excluded load took its part."""
    return st.grid_export - netted_kwh(slot, st)


def slot_cost(slot: HorizonSlot, st: Step) -> float:
    """Grid cost of the plan in ``slot``, with the excluded load (no wear). Under export the
    netted part costs the sell price it no longer earns, not the buy price (scan #18)."""
    netted = netted_kwh(slot, st)
    return st.cost + (excluded_import_kwh(slot) - netted) * slot.buy + netted * slot.sell


def solar_for_planner(slot: HorizonSlot) -> float:
    """Solar as the planner may use it when an excluded load runs (B41, SPEC-airco §5).

    Zero-meter control delivers only for the rest of the house, with the solar counted for
    that rest first; the battery only charges once the solar also covers the excluded load.
    So between ``load`` and ``load + excluded`` the solar is used up (no surplus, no export):
    solar for the planner = min(solar, load) + max(0, solar − load − excluded).
    """
    if slot.excluded_kwh <= 0:
        return slot.solar_kwh
    return min(slot.solar_kwh, slot.load_kwh) + max(0.0, slot.solar_kwh - slot.load_kwh - slot.excluded_kwh)


def price_at(slots: Sequence[PriceSlot], moment: datetime) -> PriceSlot | None:
    return next((s for s in slots if s.start <= moment < s.end), None)


def horizon_markets(prices: Sequence[PriceSlot], now: datetime, tz: tzinfo) -> list[tuple[datetime, float, bool]]:
    """(quarter start, market price, indicative) from the running quarter to the end of tomorrow.

    Empty when there is no price for the running quarter (§2.1: never plan without a price for now).
    """
    # Steps in UTC: adding 15 minutes to a local time would skip or repeat an hour on DST days.
    first = quarter_floor(now.astimezone(UTC))
    if price_at(prices, first) is None:
        return []
    end = local_midnight(2, now, tz).astimezone(UTC)
    tomorrow = local_midnight(1, now, tz).astimezone(UTC)
    # Today's pattern by local clock time, for the quarters of tomorrow without a price.
    pattern: dict[tuple[int, int], float] = {}
    t = local_midnight(0, now, tz).astimezone(UTC)
    while t < tomorrow:
        slot = price_at(prices, t)
        if slot is not None:
            local = t.astimezone(tz)
            pattern.setdefault((local.hour, local.minute), slot.price)
        t += QUARTER
    out: list[tuple[datetime, float, bool]] = []
    t = first
    last_pattern: float | None = None
    while t < end:
        slot = price_at(prices, t)
        if slot is not None:
            out.append((t, slot.price, False))
        elif t >= tomorrow:
            local = t.astimezone(tz)
            value = pattern.get((local.hour, local.minute), last_pattern)
            if value is None:
                break
            last_pattern = value
            out.append((t, value, True))
        else:
            break  # a gap today: plan up to the gap
        t += QUARTER
    return out


# --- solar ----------------------------------------------------------------------------


def solar_per_quarter(periods: Iterable[ForecastPeriod]) -> dict[datetime, float]:
    """kWh per quarter start (UTC) from forecast periods (kW, usually half-hour periods)."""
    items = sorted(((datetime.fromisoformat(p.start), p.estimate) for p in periods), key=lambda item: item[0])
    out: dict[datetime, float] = {}
    lengths = period_lengths([start for start, _ in items])
    for (start, kw), hours in zip(items, lengths, strict=True):
        # Each period over its own length (issue #394): up to the next start, at most the usual
        # step; the last one the usual step. Part of a quarter counts in part.
        end = start + timedelta(hours=hours)
        t = start
        while t < end:
            part = min(end - t, QUARTER)
            out[t] = out.get(t, 0.0) + max(kw, 0.0) * part.total_seconds() / 3600
            t += QUARTER
    return out


# --- the horizon ----------------------------------------------------------------------

BuyFn = Callable[[datetime, float], float]
SellFn = Callable[[datetime, float, bool], float]
LoadFn = Callable[[datetime, float], float]
"""(quarter start, hours ahead) → kWh in that quarter."""
SolarFn = Callable[[datetime], float]
DaylightFn = Callable[[datetime], bool]


def build_horizon(
    markets: Sequence[tuple[datetime, float, bool]],
    now: datetime,
    *,
    buy: BuyFn,
    sell: SellFn,
    load: LoadFn,
    solar: SolarFn,
    daylight: DaylightFn,
    excluded: LoadFn | None = None,
) -> list[HorizonSlot]:
    out: list[HorizonSlot] = []
    for start, market, indicative in markets:
        ahead = max((start - now).total_seconds() / 3600, 0.0)
        sun = max(solar(start), 0.0)
        out.append(
            HorizonSlot(
                start=start,
                market=market,
                buy=buy(start, market),
                sell=sell(start, market, daylight(start + QUARTER / 2)),
                load_kwh=max(load(start, ahead), 0.0),
                solar_kwh=sun,
                indicative=indicative,
                excluded_kwh=0.0 if excluded is None else max(excluded(start, ahead), 0.0),
            )
        )
    return out


# --- battery ----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BatteryInput:
    capacity_kwh: float
    """Nominal capacity of all sets."""
    soc: float
    """%."""
    min_soc: float
    max_soc: float
    charge_kw: float
    deliver_kw: float
    buffer: float = 0.0
    """%-points above min_SOC the planner keeps free (B37)."""
    eta_in: float = 0.93
    eta_out: float = 0.93
    thresholds: Thresholds = NO_THRESHOLDS
    """The engine's thresholds (scan #7)."""
    grid_limits: tuple[GridLimit, ...] = ()
    """Netgrens B.6 (``grid_limits_for``)."""
    drain_kw: float = 0.0
    """The set's own constant use (kW)."""
    eta_in_bands: tuple[tuple[float, float, float], ...] = ()
    eta_out_bands: tuple[tuple[float, float, float], ...] = ()
    """§6: measured efficiency per power band (``energy_counters.band_etas``)."""
    sets: int = 1
    peak_kw: float | None = None
    """OPDRACHT-capaciteitstarief §4: the target of quarter peak shaving; None: off."""
    peak_eur_per_kw: float = 0.0
    """€ per kW of a new monthly peak (capacity tariff incl. VAT / 12)."""
    peak_reserve_kwh: float = 0.0
    """kWh kept for peaks on top of the buffer (B37): never planned to deliver from."""

    @property
    def floor(self) -> float:
        """SOC (%) of energy 0 in the planner: min_SOC. The buffer sits above it (``reserve_kwh``)."""
        return self.min_soc

    @property
    def reserve_kwh(self) -> float:
        """The buffer (B37) in kWh: never planned to deliver from, refilled when cheap."""
        usable = self.capacity_kwh * max(self.max_soc - self.min_soc, 0.0) / 100
        buffer = self.capacity_kwh * min(max(self.buffer, 0.0), max(self.max_soc - self.min_soc, 0.0)) / 100
        return min(buffer + max(self.peak_reserve_kwh, 0.0), usable)

    def battery(self) -> Battery:
        usable = self.capacity_kwh * max(self.max_soc - self.min_soc, 0.0) / 100
        return Battery(
            usable,
            self.charge_kw,
            self.deliver_kw,
            self.eta_in,
            self.eta_out,
            self.reserve_kwh,
            self.thresholds,
            self.grid_limits,
            self.drain_kw,
            self.eta_in_bands,
            self.eta_out_bands,
            self.sets,
            self.peak_kw,
            self.peak_eur_per_kw,
        )

    @property
    def energy_now(self) -> float:
        """kWh above min_SOC, bounded to the usable energy."""
        usable = self.capacity_kwh * max(self.max_soc - self.min_soc, 0.0) / 100
        return min(max(self.capacity_kwh * (self.soc - self.min_soc) / 100, 0.0), usable)


# --- the outcome --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Block:
    action: Action
    start: datetime
    end: datetime
    kwh: float
    """L: from the grid into the battery; N/X: out of the battery; H: 0."""
    price: float
    """Mean all-in price (sell price for X)."""
    indicative: bool
    solar_kwh: float = 0.0
    """kWh from the sun into the battery in the block (AC side; OPDRACHT-zon-in-blokken)."""
    why: dict[str, Any] | None = None
    """Why this block: a code and its numbers (``core/plan_why.py``, OPDRACHT-waarom-dit-plan)."""

    def as_dict(self) -> dict[str, Any]:
        out = {
            "action": ACTION_KEYS[self.action],
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "kwh": round(self.kwh, 2),
            "price": round(self.price, 4),
            "indicative": self.indicative,
            "solar_kwh": round(self.solar_kwh, 2),
        }
        if self.why:
            out["why"] = self.why
        return out


@dataclass(slots=True)
class PlanOutcome:
    state: str
    action: Action
    """Action now (N when there is no plan)."""
    calculated_at: datetime
    slots: list[HorizonSlot] = field(default_factory=list)
    plan: Plan = field(default_factory=Plan)
    grid_kwh: list[float] = field(default_factory=list)
    """Per slot: kWh charged from the grid (L)."""
    export_kwh: list[float] = field(default_factory=list)
    """Per slot: kWh from the battery to the grid (X)."""
    energy: list[float] = field(default_factory=list)
    """Per slot: energy above the planning floor at the start (kWh)."""
    blocks: list[Block] = field(default_factory=list)
    why_notes: list[dict[str, Any]] = field(default_factory=list)
    """Notes on the whole plan (``core/plan_why.py``): limit_full, earlier_dearer, buffer, no_grid_charge, day_saving."""
    battery: BatteryInput | None = None
    duration_s: float = 0.0
    no_prices_since: datetime | None = None

    # --- key figures (without indicative slots, §2.1) ---

    def _sum(self, values: list[float], price: Callable[[HorizonSlot], float] | None = None) -> float:
        return sum(v * (price(s) if price else 1.0) for v, s in zip(values, self.slots, strict=False) if not s.indicative)

    @property
    def planned_grid_charge_kwh(self) -> float:
        return self._sum(self.grid_kwh)

    @property
    def planned_grid_charge_cost(self) -> float:
        return self._sum(self.grid_kwh, lambda s: s.buy)

    @property
    def planned_export_kwh(self) -> float:
        return self._sum(self.export_kwh)

    @property
    def planned_export_revenue(self) -> float:
        return self._sum(self.export_kwh, lambda s: s.sell)

    @property
    def expected_cost(self) -> float:
        return sum(slot_cost(s, st) for st, s in zip(self.plan.steps, self.slots, strict=False) if not s.indicative)

    @property
    def indicative_from(self) -> datetime | None:
        return next((s.start for s in self.slots if s.indicative), None)

    @property
    def empty_at(self) -> datetime | None:
        """End of the first slot in which delivering empties the battery (to the planning floor)."""
        for slot, action, st in zip(self.slots, self.plan.actions, self.plan.steps, strict=False):
            if action in (Action.DELIVER, Action.EXPORT) and st.delivered > 0 and st.energy_after <= self._reserve + 0.01:
                return slot.start + QUARTER
        return None

    @property
    def _reserve(self) -> float:
        return self.battery.reserve_kwh if self.battery is not None else 0.0

    @property
    def buffer(self) -> dict[str, Any] | None:
        """The buffer (B37): how full it is now, and when and how the plan refills it.

        ``reason`` when it is short and not refilled in the horizon: no hour in which charging
        from the grid is cheaper than buying the shortfall later, and no solar surplus.
        """
        reserve = self._reserve
        if reserve <= 0 or self.battery is None or not self.plan.steps:
            return None
        now = min(self.battery.energy_now, reserve)
        out: dict[str, Any] = {"kwh": round(reserve, 3), "now_kwh": round(now, 3), "short": now < reserve - 0.01}
        if not out["short"]:
            return out
        grid = False
        for slot, st, from_grid in zip(self.slots, self.plan.steps, self.grid_kwh, strict=False):
            grid = grid or from_grid > 0
            if st.energy_after >= reserve - 0.01:
                out["refill_at"] = (slot.start + QUARTER).isoformat()
                out["refill_by"] = "grid" if grid else "solar"
                return out
        out["refill_at"] = None
        out["reason"] = "no_cheap_moment"
        return out

    def step_at(self, start: datetime) -> tuple[Action, Step, HorizonSlot] | None:
        for slot, action, st in zip(self.slots, self.plan.actions, self.plan.steps, strict=False):
            if slot.start == start:
                return action, st, slot
        return None

    def timeline(self) -> list[dict[str, Any]]:
        """Per quarter: price, action, solar, consumption, battery (kW, + charging), SOC, grid (kW, + import)."""
        out: list[dict[str, Any]] = []
        bat = self.battery
        for slot, action, st, energy in zip(self.slots, self.plan.actions, self.plan.steps, self.energy, strict=False):
            soc = None
            if bat is not None and bat.capacity_kwh > 0:
                soc = round(bat.floor + st.energy_after / bat.capacity_kwh * 100, 1)
            hours = QUARTER.total_seconds() / 3600
            out.append(
                {
                    "start": slot.start.isoformat(),
                    "action": action.value,
                    "buy": round(slot.buy, 4),
                    "sell": round(slot.sell, 4),
                    "solar": round(slot.solar_kwh, 3),
                    "load": round(slot.load_kwh, 3),
                    "excluded": round(slot.excluded_kwh, 3),
                    "appliances": round(slot.appliance_kwh, 3),
                    "battery_kw": round((st.charged - st.delivered) / hours, 2),
                    "soc": soc,
                    "grid_kw": round((slot_import_kwh(slot, st) - slot_export_kwh(slot, st)) / hours, 2),
                    "energy": round(energy, 3),
                    "indicative": slot.indicative,
                }
            )
        return out

    def summary(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "action": self.action.value,
            "calculated_at": self.calculated_at.isoformat(),
            "duration_s": round(self.duration_s, 3),
            "slots": len(self.slots),
            "indicative_from": None if self.indicative_from is None else self.indicative_from.isoformat(),
            "grid_charge_kwh": round(self.planned_grid_charge_kwh, 3),
            "grid_charge_cost": round(self.planned_grid_charge_cost, 3),
            "export_kwh": round(self.planned_export_kwh, 3),
            "export_revenue": round(self.planned_export_revenue, 3),
            "expected_cost": round(self.expected_cost, 3),
            "empty_at": None if self.empty_at is None else self.empty_at.isoformat(),
            "no_prices_since": None if self.no_prices_since is None else self.no_prices_since.isoformat(),
            "buffer": self.buffer,
        }


def no_prices(now: datetime, since: datetime | None) -> PlanOutcome:
    return PlanOutcome(PlanState.NO_PRICES, Action.DELIVER, now, no_prices_since=since or now)


def make_plan(
    slots: Sequence[HorizonSlot],
    bat: BatteryInput,
    now: datetime,
    settings: PlannerSettings,
    previous: Action = Action.DELIVER,
) -> PlanOutcome:
    """Plan over ``slots`` (the first is the running quarter) and derive the outcome (§4)."""
    if not slots:
        return no_prices(now, None)
    battery = bat.battery()
    result = plan([s.planner_slot() for s in slots], battery, bat.energy_now, settings, previous)
    outcome = PlanOutcome(PlanState.ACTIVE, result.actions[0], now, list(slots), result, battery=bat)
    energy = bat.energy_now
    for slot, action, st in zip(slots, result.actions, result.steps, strict=True):
        hold = step(slot.planner_slot(), battery, energy, Action.HOLD)
        outcome.energy.append(energy)
        outcome.grid_kwh.append(max(st.grid_import - hold.grid_import, 0.0) if action is Action.CHARGE else 0.0)
        outcome.export_kwh.append(max(st.grid_export - hold.grid_export, 0.0) if action is Action.EXPORT else 0.0)
        energy = st.energy_after
    # L in a slot where nothing comes from the grid (battery full) costs the same as H: show and
    # carry out H, so the plan never says "charge" while nothing charges.
    full_now = False
    for i, action in enumerate(result.actions):
        # A full battery under L only tops up the set's own use (§3.2.3, ±10 Wh a quarter at 40 W):
        # that too is holding, not charging (4-12: "Laden" shown for two hours at 100 %).
        top_up = battery.drain_kw * QUARTER.total_seconds() / 3600 / max(battery.eta_in, 0.01) * 1.5
        if action is Action.CHARGE and outcome.grid_kwh[i] < MIN_GRID_CHARGE_KWH + top_up:
            result.actions[i] = Action.HOLD
            outcome.grid_kwh[i] = 0.0
            full_now = full_now or i == 0
    outcome.action = result.actions[0]
    outcome.blocks = blocks(outcome)
    if outcome.action is Action.DELIVER and bat.soc <= bat.min_soc + NEAR_LIMIT_PERCENT:
        outcome.state = PlanState.BATTERY_EMPTY
    elif (outcome.action is Action.CHARGE or full_now) and bat.soc >= bat.max_soc - NEAR_LIMIT_PERCENT:
        outcome.state = PlanState.BATTERY_FULL
    return outcome


def blocks(outcome: PlanOutcome) -> list[Block]:
    out: list[Block] = []
    rows = list(zip(outcome.slots, outcome.plan.actions, outcome.plan.steps, outcome.grid_kwh, outcome.export_kwh, strict=False))
    i = 0
    while i < len(rows):
        action = rows[i][1]
        j = i
        while j < len(rows) and rows[j][1] is action:
            j += 1
        part = rows[i:j]
        if action is Action.CHARGE:
            kwh = sum(r[3] for r in part)
        elif action in (Action.DELIVER, Action.EXPORT):
            kwh = sum(r[2].delivered for r in part)
        else:
            kwh = 0.0
        prices = [r[0].sell if action is Action.EXPORT else r[0].buy for r in part]
        indicative = any(r[0].indicative for r in part)
        solar = sum(max(r[2].charged - r[2].grid_charged, 0.0) for r in part)
        block = Block(action, part[0][0].start, part[-1][0].start + QUARTER, kwh, sum(prices) / len(prices), indicative, solar)
        if not (action is Action.DELIVER and kwh < MIN_BLOCK_KWH):
            out.append(block)
        i = j
    return out


# --- the reason (§4: one sentence in plain language) --------------------------------------

REASONS: Final[dict[str, tuple[str, str]]] = {
    "no_prices": (
        "No price for this quarter (since {since}): zero on the meter until there are prices again.",
        "Geen prijs voor dit kwartier (sinds {since}): Nul op de meter tot er weer prijzen zijn.",
    ),
    "charge_for": (
        "Charging from the grid is cheap now: {now}, the battery delivers from {time} at {later} on average.",
        "Laden uit het net is nu gunstig: {now}, de accu levert vanaf {time} bij gemiddeld {later}.",
    ),
    "charge": ("Charging from the grid: {now} now.", "Laden uit het net: {now} nu."),
    "deliver_then_charge": (
        "Delivering is worth it now: {now}, recharging at {time} costs {charge} including losses.",
        "Leveren is nu gunstig: {now}, bijladen om {time} kost {charge} inclusief verlies.",
    ),
    "deliver": ("Delivering: {now} now, no grid charging planned.", "Leveren: {now} nu, geen netladen gepland."),
    "hold_for": (
        "Holding: {now} now is too cheap to deliver; the battery delivers from {time} at {later} on average.",
        "Vasthouden: {now} nu is te goedkoop om te leveren; de accu levert vanaf {time} bij gemiddeld {later}.",
    ),
    "hold": ("Holding: {now} now; the battery waits for a better moment.", "Vasthouden: {now} nu; de accu wacht op een beter moment."),
    "hold_export": (
        "Holding, solar to the grid: exporting pays {sell} per kWh now, more than storing it for later.",
        "Vasthouden, zon naar het net: terugleveren levert nu {sell} per kWh op, meer dan opslaan voor later.",
    ),
    "export": ("Exporting from the battery pays now: {sell} per kWh.", "Terugleveren uit de accu loont nu: {sell} per kWh."),
    "reserve": ("Saved prices (the source has no price for now yet). ", "Bewaarde prijzen (de bron heeft nog geen prijs voor nu). "),
}


def _euro(value: float, language: str) -> str:
    text = f"€{value:.2f}"
    return text.replace(".", ",") if language.startswith("nl") else text


def _clock(moment: datetime, tz: tzinfo) -> str:
    return moment.astimezone(tz).strftime("%H:%M")


def reason(outcome: PlanOutcome, language: str, tz: tzinfo) -> str:
    """One sentence that explains the action now (Dutch when ``language`` starts with nl)."""
    nl = language.startswith("nl")

    def text(key: str, **params: str) -> str:
        en_text, nl_text = REASONS[key]
        return (nl_text if nl else en_text).format(**params)

    if outcome.state == PlanState.NO_PRICES or not outcome.slots:
        since = outcome.no_prices_since or outcome.calculated_at
        return text("no_prices", since=_clock(since, tz))
    prefix = text("reserve") if outcome.state == PlanState.PRICE_RESERVE else ""
    return prefix + _action_reason(outcome, language, tz, text)


def _action_reason(outcome: PlanOutcome, language: str, tz: tzinfo, text: Callable[..., str]) -> str:
    now_slot = outcome.slots[0]
    now = _euro(now_slot.buy, language)
    later_blocks = [b for b in outcome.blocks if b.start > now_slot.start]
    action = outcome.action
    if action is Action.EXPORT:
        return text("export", sell=_euro(now_slot.sell, language))
    if action is Action.HOLD_EXPORT:
        return text("hold_export", sell=_euro(now_slot.sell, language))
    if action in (Action.CHARGE, Action.HOLD):
        nxt = next((b for b in later_blocks if b.action in (Action.DELIVER, Action.EXPORT)), None)
        key = "charge" if action is Action.CHARGE else "hold"
        if nxt is None:
            return text(key, now=now)
        return text(f"{key}_for", now=now, time=_clock(nxt.start, tz), later=_euro(nxt.price, language))
    nxt = next((b for b in later_blocks if b.action is Action.CHARGE), None)
    if nxt is None:
        return text("deliver", now=now)
    bat = outcome.battery
    loss = (bat.eta_in * bat.eta_out) if bat is not None else 1.0
    return text("deliver_then_charge", now=now, time=_clock(nxt.start, tz), charge=_euro(nxt.price / loss, language))


# --- planned appliances (B36) -----------------------------------------------------------


def with_appliances(slots: Sequence[HorizonSlot], extra: Mapping[datetime, float]) -> list[HorizonSlot]:
    """The horizon with the planned runs added to the expected use."""
    if not extra:
        return list(slots)
    out = []
    for slot in slots:
        kwh = extra.get(slot.start, 0.0)
        out.append(replace(slot, load_kwh=slot.load_kwh + kwh, appliance_kwh=kwh) if kwh else slot)
    return out


TRIAL_STEPS: Final = 20
"""Coarser energy grid for judging candidate starts (speed); the final plan uses the full grid."""


def plan_appliances(
    slots: Sequence[HorizonSlot],
    bat: BatteryInput,
    now: datetime,
    settings: PlannerSettings,
    runs: Sequence[PlannedRun],
    profiles: Mapping[str, Sequence[float]],
    previous: Action = Action.DELIVER,
) -> dict[datetime, float]:
    """Best starts for the planned runs (set on the runs) and their use per quarter."""
    if not runs or not slots:
        return {}
    battery = bat.battery()
    trial = replace(settings, steps=min(settings.steps, TRIAL_STEPS))
    end = slots[-1].start + QUARTER

    # The plan has no value for energy left in the battery at its end; without one, running a
    # load late on the battery would look free. Value it at the mean buy price after losses.
    end_value = sum(s.buy for s in slots) / len(slots) * bat.eta_out

    def cost(extra: Mapping[datetime, float]) -> float:
        horizon = [s.planner_slot() for s in with_appliances(slots, extra)]
        result = plan(horizon, battery, bat.energy_now, trial, previous)
        left = result.steps[-1].energy_after if result.steps else bat.energy_now
        # Use that falls beyond the horizon is priced at the last buy price (not free).
        beyond = sum(kwh for start, kwh in extra.items() if start >= end)
        return result.cost - left * end_value + beyond * slots[-1].buy

    extra = place_runs(runs, profiles, now, cost)
    solar_shares(slots, runs, profiles)
    return extra


def solar_shares(slots: Sequence[HorizonSlot], runs: Sequence[PlannedRun], profiles: Mapping[str, Sequence[float]]) -> None:
    """``details["solar_share"]`` of every placed run (OPDRACHT-zephyr-api-appliance-plan §1a):
    the part of its use the expected solar covers, after the house and the loads the battery
    does not feed; runs earlier in the day take the solar first. An estimate (0–1)."""
    surplus = {s.start: max(0.0, s.solar_kwh - s.load_kwh - s.excluded_kwh) for s in slots}
    placed = sorted((r for r in runs if r.start is not None), key=lambda r: r.start or r.window_start)
    for run in placed:
        assert run.start is not None
        energy = quarter_energy(profiles.get(run.appliance) or default_profile(OTHER), run.start)
        total = sum(energy.values())
        covered = 0.0
        for quarter, kwh in energy.items():
            use = min(kwh, surplus.get(quarter, 0.0))
            if use > 0:
                surplus[quarter] -= use
                covered += use
        run.details["solar_share"] = round(covered / total, 2) if total > 0 else None
