"""Cost log: what electricity cost per quarter, and what it would have cost (B38, SPEC-kosten).

Per quarter ZEPHYR records grid import and export, battery charge and delivery,
solar and the market price. From that it computes the costs in three situations:

* **actual** (W): as measured;
* **without battery** (Z1): the battery's AC exchange removed, netted per quarter;
* **without battery and solar** (Z0): the whole house consumption from the grid
  (only with a solar counter).

Savings: solar = Z0 − Z1, battery = Z1 − W. The battery saving is split into
solar via the battery (two pools, solar and grid, on AC energy) and the rest,
the price difference (trade). Net metering (saldering, until 2027) is settled
per year: export above import loses the netting part.

Pure Python; the Home Assistant side feeds power samples and counter readings.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, date, datetime
from typing import Any, Final
from zoneinfo import ZoneInfo

from . import plan_check

QUARTER_SECONDS: Final = 900.0
COMPLETE_SHARE: Final = 0.95
"""A quarter counts as complete when at least this share of its time was measured."""
MAX_SAMPLE_GAP: Final = 10.0
"""s; a longer gap between samples is not integrated (HA was busy or stopped)."""


# --- tariffs -------------------------------------------------------------------

_ANY_QUARTER: Final = datetime(2000, 1, 1, tzinfo=UTC)


_NL = ZoneInfo("Europe/Amsterdam")


@dataclass(frozen=True, slots=True)
class FixedAmounts:
    """The user's own amounts of a fixed or variable contract (V18), €/kWh excl. VAT."""

    supply: float
    """Supply rate (normal or single), excl. energy tax."""
    supply_offpeak: float | None = None
    """Off-peak rate; None = a single rate."""
    feed_in: float | None = None
    """Export compensation as received (no VAT added); None = unknown (a repair asks for it)."""
    feed_in_cost: float = 0.0
    """Export costs per exported kWh, excl. VAT."""


@dataclass(frozen=True, slots=True)
class Tariffs:
    """The rates of one day: from the central tariff table or the user's own values (P4).

    Holds the resolved values only; the all-in rules are those of the vendored
    ``energieprijzen_core`` (``price_points``, ``sell_in_saldo``). €/kWh excl. VAT.
    Hourly suppliers: the caller passes the hour's average market price (``billed_market``).
    """

    energy_tax: float = 0.09161
    """Energy tax (energiebelasting), Netherlands 2026, excl. VAT."""
    vat: float = 21.0
    """%."""
    markup_import: float = 0.0
    """Supplier margin on import (inkoopvergoeding), excl. VAT."""
    markup_export: float | None = 0.0
    """Added to the market price for export outside net metering (negative = a fee), excl. VAT.
    None: unknown (the supplier does not publish it, no own value): export counts at the market price."""
    markup_export_in_saldo: float | None = None
    """Within net metering, excl. VAT; None = the import margin (the supplier gives it back)."""
    solar_bonus: float = 0.0
    """% extra on export when the market price is positive (Zonneplan: 10 %), by daylight if ``bonus_window``."""
    solar_bonus_max: float | None = None
    """€/kWh cap on the bonus (core 0.8.0, e.g. Budget Thuis from 2027); None = no cap."""
    bonus_base: str = "market"
    bonus_window: str | None = "daylight"
    export_vat: bool = False
    """Outside net metering: VAT on the export price too."""
    fixed_month: float = 0.0
    """Fixed costs per month incl. VAT (net: standing charges + grid operator − energy tax reduction)."""
    saldering_until: date = date(2027, 1, 1)
    """Net metering applies to quarters starting before this date."""
    resolution_minutes: int = 15
    """60: the supplier bills the hour's average market price."""
    source: str = "own"
    missing: tuple[str, ...] = ()
    """Fields without a value (``markup_export``): a repair asks for it."""
    fixed: FixedAmounts | None = None
    """A fixed or variable contract (V18): the user's own amounts instead of the market; None = dynamic."""
    offpeak_from: int = 23
    """Off-peak on weekdays from this hour until 07:00 (and the whole weekend), local time."""
    country: str = "NL"
    """BE (core 0.12, P5b): Belgian rules, no net metering; the fields below apply."""
    factor: float = 1.0
    """BE: factor on Belpex for import."""
    factor_export: float = 1.0
    """BE: factor on Belpex for export."""
    network: float = 0.0
    """BE: grid tariffs per kWh of the grid area (kWh tariff + ODV + surcharges), excl. VAT."""
    levies: float = 0.0
    """BE: federal levies per kWh, excl. VAT."""
    certificates_kwh: float = 0.0
    """BE (core 0.13): the supplier's contribution for green power and CHP certificates, excl. VAT."""
    grid_area: str | None = None

    @property
    def vat_factor(self) -> float:
        return 1 + self.vat / 100

    def _rates(self, saldering: bool) -> Any:
        from .vendor.energieprijzen_core.pricing import SupplierRates

        if self.country == "BE":
            from .vendor.energieprijzen_core.be import BeRates

            return BeRates(
                vat_rate=self.vat / 100,
                factor=self.factor,
                markup_import=self.markup_import,
                factor_export=self.factor_export,
                markup_export=self.markup_export,
                network=self.network,
                levies=self.levies,
                certificates=self.certificates_kwh,
                data_management_per_year=0.0,
                capacity_eur_per_kw_year=0.0,
                capacity_min_kw=2.5,
                fixed_per_day=None,
                grid_area=self.grid_area or "",
                resolution_minutes=15,  # the caller already averaged the hour (billed_market)
                meta=(),
                missing=self.missing,
            )

        return SupplierRates(
            vat_rate=self.vat / 100,
            energy_tax=self.energy_tax,
            markup_import=self.markup_import,
            markup_export=self.markup_export,
            markup_export_in_saldo=self.markup_import if self.markup_export_in_saldo is None else self.markup_export_in_saldo,
            solar_bonus=self.solar_bonus / 100,
            solar_bonus_max=self.solar_bonus_max,
            bonus_base=self.bonus_base,
            bonus_window=self.bonus_window,
            export_vat=self.export_vat,
            saldering=saldering,
            resolution_minutes=15,  # the caller already averaged the hour (billed_market)
            meta=(),
            missing=self.missing,
        )

    def _point(self, market: float, daylight: bool, saldering: bool) -> tuple[Any, Any]:
        from .vendor.energieprijzen_core.contract import QUARTER, MarketPrice
        from .vendor.energieprijzen_core.pricing import price_points

        begin = _ANY_QUARTER  # the time only matters through ``daylight``, which is given
        rates = self._rates(saldering)
        point = price_points([MarketPrice(begin, begin + QUARTER, market)], rates, lambda _t: daylight)[0]
        return point, rates

    def _fixed_point(self, start: datetime | None, saldering: bool) -> tuple[Any, Any]:
        """A fixed or variable contract (V18): the core's rules, with the market at 0."""
        from .vendor.energieprijzen_core.contract import QUARTER, MarketPrice
        from .vendor.energieprijzen_core.fixed import FixedContract, FixedRates, fixed_price_points

        assert self.fixed is not None
        f = self.fixed
        contract = FixedContract(f.supply, f.supply_offpeak, f.feed_in, f.feed_in_cost)
        missing = ("feed_in",) if f.feed_in is None else ()
        rates = FixedRates(self.vat / 100, self.energy_tax, saldering, contract, (), missing)
        begin = start or _ANY_QUARTER
        point = fixed_price_points([MarketPrice(begin, begin + QUARTER, 0.0)], rates, self.offpeak)[0]
        return point, rates

    def offpeak(self, start: datetime) -> bool:
        """Off-peak rate (dal): weekdays ``offpeak_from``–07:00 and the whole weekend, local time."""
        local = start.astimezone(_NL)
        return local.weekday() >= 5 or local.hour >= self.offpeak_from or local.hour < 7

    def buy(self, market: float, start: datetime | None = None) -> float:
        """All-in import price; ``start`` decides the off-peak rate of a fixed contract."""
        if self.fixed is not None:
            point, _ = self._fixed_point(start, False)
            return float(point.buy)
        point, _ = self._point(market, False, False)
        return float(point.buy)

    def bonus(self, market: float, daylight: bool) -> float:
        """Solar bonus per exported kWh (€); a fixed contract has none."""
        if self.fixed is not None:
            return 0.0
        point, _ = self._point(market, daylight, False)
        return 0.0 if point.sell_parts is None else float(point.sell_parts.bonus)

    def sell(self, market: float, start: datetime, daylight: bool = False) -> tuple[float, float]:
        """Export price and the part of it that exists only through net metering.

        Without a known export margin outside net metering: the market price (plus bonus when known).
        A fixed contract without a known feed-in: 0 outside net metering."""
        from .vendor.energieprijzen_core.pricing import sell_in_saldo

        # By the local day, as the core decides it (``country_rates``: ``on < saldering_until``): the
        # first quarter of 1-1-2027 starts at 23:00 UTC on 31-12 and has no net metering any more.
        local_day = start.astimezone(_NL).date() if start.tzinfo is not None else start.date()
        saldering = local_day < self.saldering_until
        if self.fixed is not None:
            from .vendor.energieprijzen_core.fixed import fixed_sell_in_saldo

            fpoint, frates = self._fixed_point(start, saldering)
            outside_fixed = 0.0 if fpoint.sell is None else float(fpoint.sell)
            within_fixed = fixed_sell_in_saldo(fpoint, frates) if saldering else None
            if within_fixed is None:
                return outside_fixed, 0.0
            return float(within_fixed), float(within_fixed) - outside_fixed
        point, rates = self._point(market, daylight, saldering)
        outside = market if point.sell is None else float(point.sell)
        if not saldering:
            return outside, 0.0
        within = sell_in_saldo(point, rates)
        if within is None:
            return outside, 0.0
        return float(within), float(within) - outside

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["fixed"] = None if self.fixed is None else asdict(self.fixed)
        data["saldering_until"] = self.saldering_until.isoformat()
        data["missing"] = list(self.missing)
        return data


# --- measuring a quarter ---------------------------------------------------------


@dataclass(slots=True)
class QuarterMeter:
    """Integrates power samples (sample and hold) into energy for the running quarter."""

    import_kwh: float = 0.0
    export_kwh: float = 0.0
    charge_kwh: float = 0.0
    discharge_kwh: float = 0.0
    set_solar_kwh: float = 0.0
    grid_seconds: float = 0.0
    battery_seconds: float = 0.0
    export_while_discharging_kwh: float = 0.0
    """Export while the batteries delivered: battery energy that went to the grid (OPDRACHT-accu-naar-net)."""
    import_while_charging_kwh: float = 0.0
    """Import while the batteries charged, outside a deliberate grid charge."""
    _last_t: float | None = None
    _grid_w: float | None = None
    _charge_w: float | None = None
    _deliver_w: float = 0.0
    _solar_w: float = 0.0
    _battery_complete: bool = True
    _deliberate: bool = False

    def sample(
        self,
        now: float,
        grid_w: float | None,
        charge_w: float | None,
        deliver_w: float = 0.0,
        set_solar_w: float = 0.0,
        battery_complete: bool = True,
        deliberate: bool = False,
    ) -> None:
        """``grid_w``: + import, − export (None = no fresh P1).

        ``charge_w`` / ``deliver_w``: AC power into and out of the batteries, both ≥ 0
        (``charge_w`` None = no set counts). ``set_solar_w``: the sets' own PV. A sample
        counts towards the battery coverage only when ``battery_complete`` (all sets counted).
        ``deliberate``: ZEPHYR charges from the grid on purpose (plan, fast charge, reserve).
        """
        if self._last_t is not None:
            dt = now - self._last_t
            if 0 < dt <= MAX_SAMPLE_GAP:
                hours = dt / 3600
                if self._grid_w is not None:
                    self.grid_seconds += dt
                    self.import_kwh += max(self._grid_w, 0.0) / 1000 * hours
                    self.export_kwh += max(-self._grid_w, 0.0) / 1000 * hours
                if self._charge_w is not None:
                    if self._battery_complete:
                        self.battery_seconds += dt
                    self.charge_kwh += max(self._charge_w, 0.0) / 1000 * hours
                    self.discharge_kwh += max(self._deliver_w, 0.0) / 1000 * hours
                    self.set_solar_kwh += max(self._solar_w, 0.0) / 1000 * hours
                    if self._grid_w is not None:
                        # Both ways at once within the second: the battery works against the meter.
                        self.export_while_discharging_kwh += min(max(-self._grid_w, 0.0), max(self._deliver_w, 0.0)) / 1000 * hours
                        if not self._deliberate:
                            self.import_while_charging_kwh += min(max(self._grid_w, 0.0), max(self._charge_w, 0.0)) / 1000 * hours
        self._last_t = now
        self._grid_w, self._charge_w, self._deliver_w = grid_w, charge_w, deliver_w
        self._solar_w, self._battery_complete, self._deliberate = set_solar_w, battery_complete, deliberate

    def take(self, now: float) -> QuarterMeter:
        """Close the quarter at ``now``: return what was measured and start a new one (values held)."""
        self.sample(now, self._grid_w, self._charge_w, self._deliver_w, self._solar_w, self._battery_complete, self._deliberate)
        done = replace(self)
        self.import_kwh = self.export_kwh = self.charge_kwh = self.discharge_kwh = self.set_solar_kwh = 0.0
        self.export_while_discharging_kwh = self.import_while_charging_kwh = 0.0
        self.grid_seconds = self.battery_seconds = 0.0
        return done


COUNTER_RESET_KWH: Final = 1.0
"""A drop to below this (or below ``COUNTER_RESET_SHARE`` of the old reading) is a new meter."""
COUNTER_RESET_SHARE: Final = 0.05
MAX_COUNTER_QUARTER_KWH: Final = 25.0
"""kWh: more in one quarter is impossible for a home (≈ 100 kW): a counter jump, not energy."""


def counter_is_reset(previous: float, current: float) -> bool:
    """A drop that is a new meter or a real reset: the new reading is small (but not 0)."""
    return 0 < current < previous and current < max(COUNTER_RESET_KWH, previous * COUNTER_RESET_SHARE)


def counter_delta(previous: float | None, current: float | None, quarters: int = 1) -> float | None:
    """Energy between two counter readings; None when it cannot be told.

    * A real reset (new meter: the new reading is small) counts from 0.
    * Any other drop (briefly 0, a step back by rounding or a restart of the inverter) is a
      glitch: None, and the old reading stays the basis (``counter_keeps_basis``). Before,
      5 559 kWh → 0 → 5 559 kWh counted the whole reading as one quarter (28-11).
    * More than ``MAX_COUNTER_QUARTER_KWH`` per quarter is a jump: None.
    """
    if previous is None or current is None:
        return None
    if current >= previous:
        delta = current - previous
        return None if delta > MAX_COUNTER_QUARTER_KWH * max(quarters, 1) else delta
    return current if counter_is_reset(previous, current) else None


COUNTER_EPS_KWH: Final = 0.0005
"""Rounding of a counter: a reading this close counts as the same."""


@dataclass(frozen=True, slots=True)
class CounterStep:
    """The outcome of one counter reading (``counter_step``)."""

    delta: float | None
    """Energy since the basis; None: not known for this step (the quarter is filled)."""
    basis: float | None
    """The reading the next one is measured from."""
    dropped: float | None
    """The low reading of a drop not yet told apart: a reset or a glitch (``pending``)."""
    kind: str
    """``ok``, ``start``, ``unknown``, ``jump``, ``pending`` (a drop, wait), ``reset`` (it went on
    from the new value: a counter that starts at 0 again, such as a counter of today),
    ``glitch`` (it came back to the old reading: the drop was no energy), ``step_back`` (a small
    drop it went on from)."""


def counter_step(basis: float | None, dropped: float | None, reading: float | None, quarters: int = 1) -> CounterStep:
    """One reading of a ``total_increasing`` counter, the way HA's statistics take it
    (OPDRACHT-zonteller-dagreset): a drop is held one reading. Back at the old reading or above:
    it was a glitch, counted from the old reading. Still low, or rising from the low value: a
    reset, counted from the low value. A small reading above 0 (``counter_is_reset``) is a reset at
    once, as before. The reading itself may be 0.
    """
    if reading is None:
        return CounterStep(None, basis, dropped, "unknown")
    if basis is None:
        return CounterStep(None, reading, None, "start")
    if dropped is not None:
        if reading >= basis - COUNTER_EPS_KWH:
            return CounterStep(counter_delta(basis, max(reading, basis), quarters), reading, None, "glitch")
        if reading >= dropped - COUNTER_EPS_KWH:
            # Still low: it went on from the low value. A big drop is a reset (a counter of today);
            # a small one a step back (rounding, a restart of the inverter), counted on the same way.
            kind = "reset" if dropped < basis * 0.5 else "step_back"
            return CounterStep(max(0.0, reading - dropped), reading, None, kind)
        return CounterStep(None, basis, reading, "pending")
    if reading >= basis - COUNTER_EPS_KWH:
        delta = counter_delta(basis, max(reading, basis), quarters)
        return CounterStep(delta, reading, None, "ok" if delta is not None else "jump")
    if counter_is_reset(basis, reading):
        return CounterStep(reading, reading, None, "reset")
    return CounterStep(None, basis, reading, "pending")


def counter_keeps_basis(previous: float | None, current: float | None) -> bool:
    """The old reading stays the basis: the new one is unknown, 0 or a drop that is no reset."""
    if previous is None:
        return False
    return current is None or (current < previous and not counter_is_reset(previous, current))


# --- one quarter -------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class QuarterInput:
    start: datetime
    """Start of the quarter (aware)."""
    minutes: float
    import_kwh: float
    export_kwh: float
    charge_kwh: float
    discharge_kwh: float
    solar_kwh: float | None
    """Total solar (counter + the sets' own PV); None = unknown."""
    market: float | None
    """Bare market price €/kWh; None = no price."""
    coverage: float = 1.0
    """Share of the quarter that was measured (0–1)."""
    stored_kwh: float | None = None
    """Energy in the battery at the end of the quarter (caps the pools)."""
    daylight: bool = False
    """Between sunrise and sunset (for the solar bonus)."""
    billed_market: float | None = None
    """The market price the supplier bills when it differs from ``market``: the hour's average
    for an hourly supplier (P4). None = ``market``."""


@dataclass(slots=True)
class Pools:
    """Origin of the energy in the battery (AC side), for 'solar via the battery'."""

    solar_kwh: float = 0.0
    grid_kwh: float = 0.0
    solar_value: float = 0.0
    """Export revenue given up when the solar in the pool was charged (€)."""
    grid_value: float = 0.0
    """What the grid energy in the pool cost when it was charged (€; 0.8.83, for the day boundary)."""

    @property
    def value(self) -> float:
        """What the energy in the battery cost (paid or given up): the battery's content in €."""
        return self.solar_value + self.grid_value

    def as_dict(self) -> dict[str, float]:
        return {
            "solar_kwh": round(self.solar_kwh, 4),
            "grid_kwh": round(self.grid_kwh, 4),
            "solar_value": round(self.solar_value, 5),
            "grid_value": round(self.grid_value, 5),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> Pools:
        data = data or {}
        return cls(
            float(data.get("solar_kwh", 0.0)),
            float(data.get("grid_kwh", 0.0)),
            float(data.get("solar_value", 0.0)),
            float(data.get("grid_value", 0.0)),
        )


RECORD_FIELDS: Final = (
    "start",
    "minutes",
    "import_kwh",
    "export_kwh",
    "charge_kwh",
    "discharge_kwh",
    "solar_kwh",
    "house_kwh",
    "market",
    "buy",
    "sell",
    "complete",
    "cost",
    "cost_no_battery",
    "cost_no_solar",
    "saldering",
    "saldering_no_battery",
    "import_no_battery_kwh",
    "export_no_battery_kwh",
    "solar_direct_kwh",
    "solar_via_battery",
    "solar_direct_value",
    "solar_export_value",
    "solar_bonus_value",
    "fixed",
    "plan_action",
    "plan_cost",
    "soc",
    "excluded_kwh",
    "vacation",
    "ahead_load_kwh",
    "ahead_excluded_kwh",
    "ahead_solar_kwh",
    "ahead_import_kwh",
    "ahead_export_kwh",
    "ahead_cost",
    "ahead_soc",
    "battery_source",
    "estimated",
    "corrected_at",
    "status",
    "solar_ext_kwh",
    "measured_share",
    "price_source",
)
"""Fields of a stored quarter (and the CSV columns). ``plan_*``: the plan at the start of the quarter.
``soc``: state of charge at the end of the quarter (%, 0.8.2), for the panel's past.
``excluded_kwh`` (B41), ``vacation`` (B42). ``ahead_*``: the day-ahead plan (plan against reality, 0.8.21).
``battery_source``: ``counters`` (own energy counters) or ``meter``; ``estimated`` / ``corrected_at``: energy
of a filled counter gap was added afterwards (SPEC-tellers T3). ``status``: ``measured`` / ``estimated`` /
``missing`` (0.8.79); ``fill`` (method per flow), ``fill_kwh`` (kWh added per flow) and ``fill_causes``
(``p1``, ``set``, ``solar_counter``, ``ha_off``, ``price``) say how it was filled. Kept but not exported: ``pools`` (before the
quarter), ``stored_kwh``, ``daylight``, ``coverage``."""


def _r(value: float | None, digits: int = 4) -> float | None:
    return None if value is None else round(value, digits)


def evaluate(q: QuarterInput, tariffs: Tariffs, pools: Pools, days_in_month: int = 30) -> dict[str, Any]:
    """Costs of one quarter in the three situations. Updates ``pools`` in place."""
    imp, exp, chg, dis = q.import_kwh, q.export_kwh, q.charge_kwh, q.discharge_kwh
    n1 = imp - exp - chg + dis
    imp_nb, exp_nb = max(n1, 0.0), max(-n1, 0.0)
    house = None if q.solar_kwh is None else imp - exp + q.solar_kwh - chg + dis
    direct = None if q.solar_kwh is None else max(q.solar_kwh - exp_nb, 0.0)

    buy = sell = sal_part = None
    billed = q.market if q.billed_market is None else q.billed_market
    if billed is not None:
        buy = tariffs.buy(billed, q.start)
        sell, sal_part = tariffs.sell(billed, q.start, q.daylight)

    # Pools: charged from solar = what would otherwise have been exported.
    from_solar_charge = min(chg, exp_nb)
    pools.solar_kwh += from_solar_charge
    pools.grid_kwh += chg - from_solar_charge
    if sell is not None:
        pools.solar_value += from_solar_charge * max(sell, 0.0)
    if buy is not None:
        pools.grid_value += (chg - from_solar_charge) * buy
    total = pools.solar_kwh + pools.grid_kwh
    from_solar = released = lost = 0.0
    if dis > 0 and total > 0:
        share = pools.solar_kwh / total
        from_solar = min(dis * share, pools.solar_kwh)
        released = pools.solar_value * (from_solar / pools.solar_kwh) if pools.solar_kwh > 0 else 0.0
        taken = min(dis, total)
        pools.solar_kwh -= from_solar
        pools.solar_value -= released
        from_grid = min(taken - from_solar, pools.grid_kwh)
        if pools.grid_kwh > 0:
            pools.grid_value -= pools.grid_value * from_grid / pools.grid_kwh
        pools.grid_kwh = max(pools.grid_kwh - from_grid, 0.0)
    if q.stored_kwh is not None:
        total = pools.solar_kwh + pools.grid_kwh
        if total > q.stored_kwh:
            scale = max(q.stored_kwh, 0.0) / total if total > 0 else 0.0
            lost = pools.solar_value * (1 - scale)  # conversion losses of stored solar
            pools.solar_kwh *= scale
            pools.grid_kwh *= scale
            pools.solar_value *= scale
            pools.grid_value *= scale

    cost = cost_nb = cost_ns = sal = sal_nb = via = None
    sun_direct = sun_export = sun_bonus = None
    if buy is not None and sell is not None and sal_part is not None:
        cost = imp * buy - exp * sell
        cost_nb = imp_nb * buy - exp_nb * sell
        cost_ns = None if house is None else house * buy
        sal = exp * sal_part
        sal_nb = exp_nb * sal_part
        via = from_solar * buy - released - lost
        if direct is not None and q.market is not None:
            # OPDRACHT-besparing-zon: what the panels saved, split (Z0 − Z1 = direct + export).
            sun_direct = direct * buy
            sun_export = exp_nb * sell
            sun_bonus = exp_nb * tariffs.bonus(billed if billed is not None else q.market, q.daylight)

    return {
        "start": q.start.isoformat(),
        "minutes": q.minutes,
        "import_kwh": _r(imp),
        "export_kwh": _r(exp),
        "charge_kwh": _r(chg),
        "discharge_kwh": _r(dis),
        "solar_kwh": _r(q.solar_kwh),
        "house_kwh": _r(house),
        "market": _r(q.market, 5),
        **({"billed_market": _r(q.billed_market, 5)} if q.billed_market is not None and q.billed_market != q.market else {}),
        "buy": _r(buy, 5),
        "sell": _r(sell, 5),
        "complete": q.coverage >= COMPLETE_SHARE,
        "cost": _r(cost, 5),
        "cost_no_battery": _r(cost_nb, 5),
        "cost_no_solar": _r(cost_ns, 5),
        "saldering": _r(sal, 5),
        "saldering_no_battery": _r(sal_nb, 5),
        "import_no_battery_kwh": _r(imp_nb),
        "export_no_battery_kwh": _r(exp_nb),
        "solar_direct_kwh": _r(direct),
        "solar_via_battery": _r(via, 5),
        "solar_direct_value": _r(sun_direct, 5),
        "solar_export_value": _r(sun_export, 5),
        "solar_bonus_value": _r(sun_bonus, 5),
        "fixed": round(tariffs.fixed_month / days_in_month * q.minutes / 1440, 5),
        "content": {"solar": round(pools.solar_value, 5), "grid": round(pools.grid_value, 5)},
        "plan_action": None,
        "plan_cost": None,
    }


# --- totals ---------------------------------------------------------------------------

SUM_FIELDS: Final = (
    "import_kwh",
    "export_kwh",
    "charge_kwh",
    "discharge_kwh",
    "import_no_battery_kwh",
    "export_no_battery_kwh",
    "fixed",
)
PRICED_FIELDS: Final = ("cost", "cost_no_battery", "saldering", "saldering_no_battery", "solar_via_battery", "buy")
SOLAR_FIELDS: Final = ("solar_kwh", "house_kwh", "solar_direct_kwh")
SOLAR_VALUE_FIELDS: Final = ("solar_direct_value", "solar_export_value", "solar_bonus_value")
"""€ per priced quarter with solar (OPDRACHT-besparing-zon); direct + export = Z0 − Z1."""


def add_to_day(day: dict[str, float], record: Mapping[str, Any]) -> None:
    """Add a quarter to a day total (a plain dict, as stored)."""
    day["quarters"] = day.get("quarters", 0) + 1
    status = quarter_status(record)
    if status == "missing":
        day["incomplete"] = day.get("incomplete", 0) + 1  # nothing to fill it with: the amounts are too low
    elif status == "measured" and record.get("source") == "statistics":
        # Measured afterwards from the statistics of the battery counters (OPDRACHT-oude-kwartieren-net).
        day["measured_statistics"] = day.get("measured_statistics", 0) + 1
    elif status == "estimated":
        day["estimated"] = day.get("estimated", 0) + 1
        for method in set((record.get("fill") or {}).values()):
            day[f"method_{method}"] = day.get(f"method_{method}", 0) + 1
        for cause in record.get("fill_causes") or ():
            day[f"cause_{cause}"] = day.get(f"cause_{cause}", 0) + 1
        for name, kwh in (record.get("fill_kwh") or {}).items():
            day[f"filled_{name}"] = day.get(f"filled_{name}", 0.0) + float(kwh or 0.0)
    if record.get("price_source") == "interpolated":
        day["price_interpolated"] = day.get("price_interpolated", 0) + 1
    for name in SUM_FIELDS:
        day[name] = day.get(name, 0.0) + float(record.get(name) or 0.0)
    for name in AGAINST_FIELDS:
        if record.get(name) is not None:
            day[name] = round(day.get(name, 0.0) + float(record[name]), 4)
    if record.get("cost") is None:
        day["no_price"] = day.get("no_price", 0) + 1
    else:
        day["priced"] = day.get("priced", 0) + 1
        for name in PRICED_FIELDS:
            day[name] = day.get(name, 0.0) + float(record.get(name) or 0.0)
    if record.get("solar_kwh") is None:
        day["no_solar"] = day.get("no_solar", 0) + 1
    else:
        for name in SOLAR_FIELDS:
            day[name] = day.get(name, 0.0) + float(record.get(name) or 0.0)
        if record.get("cost_no_solar") is not None:
            day["cost_no_solar"] = day.get("cost_no_solar", 0.0) + float(record["cost_no_solar"])
            # The no-battery cost of the same quarters: solar over part of a period (0.8.108).
            day["cost_no_battery_solar"] = day.get("cost_no_battery_solar", 0.0) + float(record.get("cost_no_battery") or 0.0)
            day["solar_priced"] = day.get("solar_priced", 0) + 1
            for name in SOLAR_VALUE_FIELDS:
                day[name] = day.get(name, 0.0) + float(record.get(name) or 0.0)
    plan_check.add_to_day(day, record)
    _content_to_day(day, record)
    for key in list(day):
        if isinstance(day[key], float):
            day[key] = round(day[key], 5)


def _content_to_day(day: dict[str, Any], record: Mapping[str, Any]) -> None:
    """The battery's content in € at the start and end of the day (TOETS-besparing §5, 0.8.83).

    Kept apart from the summed fields: a period takes the start of its first day and the end of
    its last. Quarters are added in time order; a correction refreshes it (``refresh_content``).
    """
    content = record.get("content")
    if not isinstance(content, Mapping):
        return
    box = day.setdefault("content", {})
    pools = record.get("pools")
    if "start" not in box and isinstance(pools, Mapping) and "grid_value" in pools:
        box["start"] = {"solar": float(pools.get("solar_value", 0.0)), "grid": float(pools.get("grid_value", 0.0))}
    box["end"] = {"solar": float(content.get("solar", 0.0)), "grid": float(content.get("grid", 0.0))}


def refresh_content(day: dict[str, Any], records: Iterable[Mapping[str, Any]]) -> None:
    """Set a day's battery content again from its quarters (in time order), after a correction."""
    day.pop("content", None)
    for record in records:
        _content_to_day(day, record)


def quarter_status(record: Mapping[str, Any]) -> str:
    """``measured``, ``estimated`` (filled, OPDRACHT-onvolledige-kwartieren) or ``missing``.

    Quarters from before 0.8.79 have no status: incomplete ones count as missing, quarters with
    energy from a filled counter gap (T3) as estimated.
    """
    status = record.get("status")
    if isinstance(status, str):
        return status
    if not record.get("complete", True):
        return "missing"
    return "estimated" if record.get("estimated") else "measured"


@dataclass(slots=True)
class Summary:
    """Costs and savings over a period, derived from day totals."""

    days: int = 0
    totals: dict[str, float] = field(default_factory=dict)
    saldering_correction: float = 0.0
    saldering_correction_no_battery: float = 0.0
    content_start: Mapping[str, float] | None = None
    content_end: Mapping[str, float] | None = None
    """The battery's content (€, solar and grid part) at the start and end of the period."""

    def __post_init__(self) -> None:
        box: Any = self.totals.get("content")
        if self.content_start is None and self.content_end is None and isinstance(box, Mapping):
            self.content_start, self.content_end = box.get("start"), box.get("end")

    @property
    def content_change(self) -> tuple[float, float]:
        """Change of the battery's content over the period (solar, grid), in €.

        What was charged and is still in the battery at the end was paid in this period but
        earns only in a later one; what was delivered from an earlier charge earns now but was
        paid before. Counting the change keeps day and week figures from swinging with the
        state of charge (TOETS-besparing bevinding 2). Over a longer period it adds up to 0.
        """
        if self.content_start is None or self.content_end is None:
            return 0.0, 0.0
        return (
            float(self.content_end.get("solar", 0.0)) - float(self.content_start.get("solar", 0.0)),
            float(self.content_end.get("grid", 0.0)) - float(self.content_start.get("grid", 0.0)),
        )

    @property
    def cost(self) -> float | None:
        if not self.totals.get("priced"):
            return None
        return self.totals.get("cost", 0.0) + self.saldering_correction

    @property
    def cost_no_battery(self) -> float | None:
        if not self.totals.get("priced"):
            return None
        return self.totals.get("cost_no_battery", 0.0) + self.saldering_correction_no_battery

    @property
    def solar_known(self) -> bool:
        """Every priced quarter has a solar value (the no-solar cost is complete)."""
        return bool(self.totals.get("priced")) and self.totals.get("solar_priced", 0) == self.totals.get("priced", 0)

    @property
    def has_solar(self) -> bool:
        """Some priced quarters have a solar value: the solar savings are shown, over those
        quarters (OPDRACHT-besparing-volledig eis 2; before, one quarter without solar hid the
        solar of a whole month)."""
        return bool(self.totals.get("solar_priced"))

    @property
    def solar_quarters_missing(self) -> int:
        """Priced quarters without a solar value (0 when solar is complete or not known at all)."""
        if not self.has_solar:
            return 0
        return max(int(self.totals.get("priced", 0)) - int(self.totals.get("solar_priced", 0)), 0)

    @property
    def savings_battery(self) -> float | None:
        cost, cost_nb = self.cost, self.cost_no_battery
        return None if cost is None or cost_nb is None else cost_nb - cost + sum(self.content_change)

    @property
    def savings_solar(self) -> float | None:
        """No solar against no battery: over the whole period when solar is complete (with the
        saldering correction), otherwise over the quarters with solar."""
        cost_nb = self.cost_no_battery
        if cost_nb is None or not self.has_solar:
            return None
        if self.solar_known:
            return self.totals.get("cost_no_solar", 0.0) - cost_nb
        if "cost_no_battery_solar" not in self.totals:
            return None  # day totals from before 0.8.108 without the matching no-battery cost
        return self.totals.get("cost_no_solar", 0.0) - self.totals["cost_no_battery_solar"]

    @property
    def self_consumption(self) -> float | None:
        """Share of the solar the house used itself (directly or later from the battery)."""
        solar = self.totals.get("solar_kwh")
        if not solar or solar <= 0 or self.totals.get("no_solar"):
            return None
        return max(min((solar - self.totals.get("export_kwh", 0.0)) / solar, 1.0), 0.0)

    @property
    def savings(self) -> float | None:
        """Solar + battery when solar is known; otherwise the battery alone."""
        battery = self.savings_battery
        if battery is None:
            return None
        solar = self.savings_solar
        return battery + (solar or 0.0)

    def as_dict(self) -> dict[str, Any]:
        t = self.totals
        battery = self.savings_battery
        via = t["solar_via_battery"] + self.content_change[0] if t.get("priced") and "solar_via_battery" in t else None
        solar_change, grid_change = self.content_change
        house = t.get("house_kwh")
        cost = self.cost
        priced = t.get("priced", 0)

        def r(v: float | None, d: int = 2) -> float | None:
            return None if v is None else round(v, d)

        return {
            "cost": r(cost),
            "cost_no_battery": r(self.cost_no_battery),
            "cost_no_solar": r(t.get("cost_no_solar")) if self.has_solar else None,
            "savings": r(self.savings),
            "savings_solar": r(self.savings_solar),
            "savings_battery": r(battery),
            "savings_solar_via_battery": r(via),
            "savings_trade": r(None if battery is None or via is None else battery - via),
            "savings_total": r(self.savings if self.savings_solar is not None else None),
            "solar_direct_value": r(t.get("solar_direct_value")) if self.has_solar else None,
            "solar_export_value": r(t.get("solar_export_value")) if self.has_solar else None,
            "solar_bonus_value": r(t.get("solar_bonus_value")) if self.has_solar else None,
            "solar_direct_kwh": r(t.get("solar_direct_kwh"), 3),
            "self_consumption": r(self.self_consumption, 3),
            "includes_solar": self.savings_solar is not None,
            "solar_quarters_missing": self.solar_quarters_missing,
            "battery_content_change": r(solar_change + grid_change),
            "battery_content_end": r(None if self.content_end is None else sum(float(v) for v in self.content_end.values())),
            "fixed": r(t.get("fixed", 0.0)),
            "cost_incl_fixed": r(None if cost is None else cost + t.get("fixed", 0.0)),
            "saldering_correction": r(self.saldering_correction),
            "import_kwh": r(t.get("import_kwh", 0.0), 3),
            "export_kwh": r(t.get("export_kwh", 0.0), 3),
            "charge_kwh": r(t.get("charge_kwh", 0.0), 3),
            "discharge_kwh": r(t.get("discharge_kwh", 0.0), 3),
            "solar_kwh": r(t.get("solar_kwh"), 3),
            "house_kwh": r(house, 3),
            "effective_price": r(cost / house, 4) if cost is not None and house and self.solar_known else None,
            "mean_buy_price": r(t["buy"] / priced, 4) if priced and "buy" in t else None,
            "quarters": int(t.get("quarters", 0)),
            "incomplete_quarters": int(t.get("incomplete", 0)),
            "missing_quarters": int(t.get("incomplete", 0)),
            "estimated_quarters": int(t.get("estimated", 0)),
            "price_interpolated_quarters": int(t.get("price_interpolated", 0)),
            "quarters_without_price": int(t.get("no_price", 0)),
        }


def _sum(days: Iterable[Mapping[str, float]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for day in days:
        for key, value in day.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out[key] = out.get(key, 0) + value
    return out


def summarize(days: Mapping[str, Mapping[str, float]], first: date, last: date, tariffs: Tariffs) -> Summary:
    """Summary of the days ``first``..``last`` (inclusive, local dates as ISO keys).

    The yearly net-metering correction is applied for every calendar year whose
    whole range lies inside the period (in practice: the year summary).
    """
    selected = {k: v for k, v in days.items() if first.isoformat() <= k <= last.isoformat()}
    boxes: list[Any] = [box for _, v in sorted(selected.items()) if isinstance(box := v.get("content"), Mapping)]
    starts = [b["start"] for b in boxes if "start" in b]
    ends = [b["end"] for b in boxes if "end" in b]
    summary = Summary(
        days=len(selected),
        totals=_sum(selected.values()),
        content_start=starts[0] if starts else None,
        content_end=ends[-1] if ends else None,
    )
    if first.month == 1 and first.day == 1 and first.year == last.year and first < tariffs.saldering_until:
        summary.saldering_correction = saldering_correction(summary.totals, "")
        summary.saldering_correction_no_battery = saldering_correction(summary.totals, "_no_battery")
    return summary


def saldering_correction(totals: Mapping[str, float], suffix: str) -> float:
    """Extra cost because export above import is not netted (share of the netting part)."""
    imp = totals.get(f"import{suffix}_kwh", 0.0)
    exp = totals.get(f"export{suffix}_kwh", 0.0)
    part = totals.get(f"saldering{suffix}", 0.0)
    if exp <= imp or exp <= 0:
        return 0.0
    return (exp - imp) / exp * part


# --- export ---------------------------------------------------------------------------------


def to_csv(records: Iterable[Mapping[str, Any]]) -> str:
    """CSV (comma, decimal point) with the fields of RECORD_FIELDS."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=[*RECORD_FIELDS, *CSV_EXTRA], extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for record in records:
        row = {k: ("" if record.get(k) is None else record.get(k)) for k in RECORD_FIELDS}
        fill = record.get("fill")
        row["source"] = record.get("source") or ""
        row["fill"] = " ".join(f"{flow}:{method}" for flow, method in sorted(fill.items())) if isinstance(fill, Mapping) else ""
        row["fill_causes"] = " ".join(str(c) for c in record.get("fill_causes") or [])
        for name in AGAINST_FIELDS:
            row[name] = "" if record.get(name) is None else record[name]
        writer.writerow(row)
    return out.getvalue()


AGAINST_FIELDS: Final = ("export_while_discharging_kwh", "import_while_charging_kwh")
"""Per quarter, from the second-by-second integration: the battery working against the meter
(OPDRACHT-accu-naar-net §3.1). Distribution only; the totals stay those of the meter counters."""

CSV_EXTRA: Final = ("source", "fill", "fill_causes", *AGAINST_FIELDS)
"""CSV only: where a quarter's energy came from (``statistics``), how each flow was filled
(``charge_kwh:statistics solar_ext_kwh:night``) and why (OPDRACHT-nacht-geschat)."""
