"""Complete the whole cost log once and evaluate it again (OPDRACHT-besparing-volledig eis 1, 2).

Quarters from before 0.8.31/0.8.32 miss the inputs a later correction needs (``pools``,
``daylight``, ``coverage``); the history fill skipped them, so they stayed *without data* for
good. Quarters without a solar value (a counter without reading, a quarter made by the history
fill) hid the solar of a whole period. This module, run once over the whole log in time order:

1. sets the missing inputs: ``daylight`` from the sun, ``stored_kwh`` from ``soc`` × capacity,
   ``coverage`` from the old ``complete`` flag;
2. fills the battery energy of quarters without data: from the recorder statistics of the
   battery counters (per quarter, method ``statistics``) when given, else by the fill rule
   (neighbours, then the same quarter over the last 7 days); an earlier estimate of the battery
   is replaced by the statistics when they are there, and an estimate never makes the house use
   negative (``cap_house``);
3. fills a missing price between the nearest known ones (``interpolated``);
4. fills a missing solar value: 0 at night (method ``night``, no estimate), else between the neighbours (or the 7-day mean);
5. evaluates the whole series again from the first quarter (empty pools there when the first
   quarter has none) and sets ``status`` on every quarter.

``missing`` only stays where there is nothing at all to fill with.
Pure Python; ``cost_recorder`` supplies the quarters, the sun and the statistics.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any, Final

from .cost_correction import KEEP_FROM_OLD
from .costs import QUARTER_SECONDS, Pools, QuarterInput, Tariffs, evaluate, quarter_status
from .quarter_fill import (
    INTERPOLATED,
    NIGHT,
    SHORT_GAP,
    STATUS_ESTIMATED,
    STATUS_MEASURED,
    STATUS_MISSING,
    Part,
    fill_part,
    history_mean,
    interpolate,
    neighbour_value,
)

STATISTICS: Final = "statistics"
"""Fill method: battery energy per quarter from the recorder statistics of the battery counters."""
BATTERY_FLOWS: Final = ("charge_kwh", "discharge_kwh")
GRID_FLOWS: Final = ("import_kwh", "export_kwh")
PRICE_REACH: Final = 8
"""Quarters to look before and after for a known price."""
SOLAR_REACH: Final = 4
"""Quarters to look before and after for a known solar value."""
NEIGHBOUR_REACH: Final = 8
"""Quarters to look before and after for a quarter with data, to fill one without."""


@dataclass(slots=True)
class CompleteResult:
    pools: Pools
    """The pools after the last quarter."""
    inputs: int = 0
    """Quarters that got their missing inputs (``pools``/``daylight``/``coverage``)."""
    battery: dict[str, int] = field(default_factory=dict)
    """Quarters without data filled, per method (``statistics``, ``interpolated``, ``history``)."""
    prices: int = 0
    solar: int = 0
    still_missing: int = 0
    capped: int = 0
    """Quarters whose estimated battery energy was cut back to a house use of at least 0."""


ESTIMATING: Final = frozenset({"interpolated", "own_rate", "history", "scaled", "none"})
"""Fill methods that are an estimate; ``statistics`` and ``counter`` come from counters."""


def measured_from_counters(record: dict[str, Any]) -> str:
    """The status of a completed quarter: a quarter whose only fill came from the statistics of
    the battery counters (with a real price) is measured, ``source: statistics`` (achteraf uit
    tellers; OPDRACHT-oude-kwartieren-net eis 2). ``estimated`` only for a real estimate."""
    status = record["status"]
    methods = set((record.get("fill") or {}).values())
    if status == STATUS_MISSING or not methods or not methods <= {STATISTICS, NIGHT, SHORT_GAP}:
        return STATUS_ESTIMATED if status != STATUS_MISSING and methods & ESTIMATING else str(status)
    if record.get("price_source") == "interpolated":
        return STATUS_ESTIMATED  # (``estimated`` follows from the status, so it is no reason itself)
    if STATISTICS in methods:
        record["source"] = STATISTICS
    return STATUS_MEASURED


def undo_grid_fill(records: list[dict[str, Any]]) -> int:
    """Take back what the completion of 0.8.108 added to import and export in quarters from
    before 0.8.31 (no ``measured_share``): their grid flows came from the P1 counters and were
    complete (OPDRACHT-oude-kwartieren-net eis 1). Changes ``records`` in place; returns the
    number of quarters changed. The caller evaluates them again."""
    changed = 0
    for record in records:
        if "measured_share" in record:
            continue  # closed live since 0.8.79: its fill is right
        methods = dict(record.get("fill") or {})
        added = dict(record.get("fill_kwh") or {})
        touched = False
        for flow in GRID_FLOWS:
            if flow not in methods:
                continue
            record[flow] = round(max(float(record.get(flow) or 0.0) - float(added.pop(flow, 0.0) or 0.0), 0.0), 4)
            methods.pop(flow)
            touched = True
        if not touched:
            continue
        changed += 1
        if methods:
            record["fill"], record["fill_kwh"] = methods, {k: v for k, v in added.items() if v}
        else:
            for key in ("fill", "fill_kwh"):
                record.pop(key, None)
    return changed


def cap_house(record: dict[str, Any], methods: Mapping[str, str], added: dict[str, float]) -> bool:
    """Keep the house use of a quarter with an estimated battery flow at 0 or more: the estimate
    may not charge more than came in (Bjorn 29-11: 26-11 01:15 charged 0,791 kWh with 0,692 kWh
    import, house −0,099). Lowers an estimated charge (by at most what was added), then raises an
    estimated discharge. Measured and counted energy is left alone. Changes ``record`` and
    ``added`` in place; True when it changed something."""
    flows = {flow: float(record.get(flow) or 0.0) for flow in (*GRID_FLOWS, *BATTERY_FLOWS)}
    house = flows["import_kwh"] - flows["export_kwh"] + flows["discharge_kwh"] - flows["charge_kwh"] + float(record.get("solar_kwh") or 0.0)
    deficit = round(-house, 4)
    if deficit <= 0:
        return False
    changed = False
    if methods.get("charge_kwh") in ESTIMATING:
        cut = min(deficit, max(float(added.get("charge_kwh") or 0.0), 0.0), flows["charge_kwh"])
        if cut > 0:
            record["charge_kwh"] = round(flows["charge_kwh"] - cut, 4)
            added["charge_kwh"] = round(float(added.get("charge_kwh") or 0.0) - cut, 4)
            deficit = round(deficit - cut, 4)
            changed = True
    if deficit > 0 and methods.get("discharge_kwh") in ESTIMATING:
        record["discharge_kwh"] = round(flows["discharge_kwh"] + deficit, 4)
        added["discharge_kwh"] = round(float(added.get("discharge_kwh") or 0.0) + deficit, 4)
        changed = True
    return changed


def _nearest(records: list[dict[str, Any]], index: int, key: str, reach: int, step: int) -> Any:
    for j in range(index + step, index + step * (reach + 1), step):
        if 0 <= j < len(records) and records[j].get(key) is not None:
            return records[j][key]
    return None


def complete_series(
    records: list[dict[str, Any]],
    *,
    daylight_of: Callable[[datetime], bool],
    capacity_kwh: float | None,
    solar: bool,
    statistics: Mapping[str, tuple[float, float]],
    grid_counted: bool = False,
    tariffs_for: Callable[[date], Tariffs],
    days_in_month: Callable[[date], int],
    tz: tzinfo,
) -> CompleteResult:
    """Complete ``records`` (all months, oldest first; changed in place) and evaluate them again.

    ``statistics``: per quarter start (ISO, UTC) the charged and discharged kWh from the
    recorder statistics of the battery counters. ``solar``: the installation has a solar counter.
    ``grid_counted``: import and export come from the P1 counters; in quarters from before
    0.8.31 (no ``coverage``) they were complete, only the battery was not
    (OPDRACHT-oude-kwartieren-net): the grid flows are then left as they are.
    """
    first_pools = records[0].get("pools") if records else None
    result = CompleteResult(pools=Pools.from_dict(first_pools) if isinstance(first_pools, Mapping) else Pools())
    if not records:
        return result
    by_start = {r["start"]: r for r in records}
    step = timedelta(seconds=QUARTER_SECONDS)

    def history(start: datetime, flow: str) -> float | None:
        earlier = [by_start.get((start - timedelta(days=d)).isoformat()) for d in range(1, 8)]
        return history_mean([r for r in earlier if r is not None], flow)

    # 1–4: inputs, battery energy, price and solar per quarter.
    for index, record in enumerate(records):
        start = datetime.fromisoformat(record["start"])
        record.setdefault("minutes", QUARTER_SECONDS / 60)
        if "daylight" not in record or "coverage" not in record:
            result.inputs += 1
        if "daylight" not in record:
            record["daylight"] = daylight_of(start + step / 2)
        if "stored_kwh" not in record:
            soc = record.get("soc")
            record["stored_kwh"] = None if soc is None or not capacity_kwh else round(float(soc) / 100 * capacity_kwh, 4)
        old = "coverage" not in record
        if old:
            record["coverage"] = 1.0 if record.get("complete", True) else 0.5
        if "status" not in record:
            record["status"] = quarter_status(record)
        methods: dict[str, str] = dict(record.get("fill") or {})
        added: dict[str, float] = dict(record.get("fill_kwh") or {})
        causes: set[str] = set(record.get("fill_causes") or ())
        counted = statistics.get(record["start"])
        if counted is not None and record["status"] != STATUS_MISSING and any(methods.get(f) in ESTIMATING for f in BATTERY_FLOWS):
            # Estimated before (an earlier completion, the history fill), now counted: the
            # statistics hold the whole quarter (Bjorn 29-11, the night of 25/26-11).
            for position, flow in enumerate(BATTERY_FLOWS):
                measured = float(record.get(flow) or 0.0) - float(added.get(flow) or 0.0)
                record[flow] = round(counted[position], 4)
                added[flow] = round(counted[position] - measured, 4)
                methods[flow] = STATISTICS
            result.battery[STATISTICS] = result.battery.get(STATISTICS, 0) + 1
        if record["status"] == STATUS_MISSING:
            share = float(record.get("coverage") or 0.0)
            # The nearest quarters with data on either side (a run of quarters without data
            # lies between the same two neighbours).
            prev = next(
                (records[j] for j in range(index - 1, max(index - NEIGHBOUR_REACH, 0) - 1, -1) if records[j]["status"] != STATUS_MISSING),
                None,
            )
            nxt = next(
                (
                    records[j]
                    for j in range(index + 1, min(index + NEIGHBOUR_REACH, len(records) - 1) + 1)
                    if quarter_status(records[j]) != STATUS_MISSING
                ),
                None,
            )
            filled_any = False
            flows = BATTERY_FLOWS if old and grid_counted else (*GRID_FLOWS, *BATTERY_FLOWS)
            for flow in flows:
                if flow in BATTERY_FLOWS and counted is not None:
                    value = counted[BATTERY_FLOWS.index(flow)]
                    added[flow] = round(value - float(record.get(flow) or 0.0), 4)
                    record[flow] = round(value, 4)
                    methods[flow] = STATISTICS
                    filled_any = True
                    continue
                done = fill_part(
                    Part(float(record.get(flow) or 0.0), share),
                    neighbour_value(prev, flow),
                    neighbour_value(nxt, flow),
                    history(start, flow),
                )
                if done is None:
                    continue
                if done.method == "none":
                    continue
                added[flow] = round(done.added, 4)
                record[flow] = round(done.kwh, 4)
                methods[flow] = done.method
                filled_any = True
            if filled_any:
                record["coverage"] = 1.0
                record["status"] = STATUS_ESTIMATED
                causes.add("history")
                for flow in BATTERY_FLOWS:
                    if flow in methods:
                        result.battery[methods[flow]] = result.battery.get(methods[flow], 0) + 1
                        break
            else:
                result.still_missing += 1
        if cap_house(record, methods, added):
            result.capped += 1
        if record.get("market") is None:
            prices = interpolate(_nearest(records, index, "market", PRICE_REACH, -1), _nearest(records, index, "market", PRICE_REACH, 1), 1)
            if prices:
                record["market"] = prices[0]
                record["price_source"] = "interpolated"
                causes.add("price")
                result.prices += 1
        if not record["daylight"] and methods.get("solar_ext_kwh") == INTERPOLATED and not float(added.get("solar_ext_kwh") or 0.0):
            # Filled with 0 at night by 0.8.108–0.8.114 and counted as estimated: night is 0.
            methods["solar_ext_kwh"] = NIGHT
            added.pop("solar_ext_kwh", None)
            causes.discard("solar_counter")
        if solar and record.get("solar_kwh") is None and not record["daylight"]:
            record["solar_kwh"] = 0.0
            methods["solar_ext_kwh"] = NIGHT
            result.solar += 1
        elif solar and record.get("solar_kwh") is None:
            around = interpolate(
                _nearest(records, index, "solar_kwh", SOLAR_REACH, -1), _nearest(records, index, "solar_kwh", SOLAR_REACH, 1), 1
            )
            guess = history(start, "solar_kwh")
            value = around[0] if around else (guess if guess is not None else 0.0)
            record["solar_kwh"] = round(max(value, 0.0), 4)
            methods["solar_ext_kwh"] = INTERPOLATED
            added["solar_ext_kwh"] = record["solar_kwh"]
            causes.add("solar_counter")
            if record["status"] != STATUS_MISSING:
                record["status"] = STATUS_ESTIMATED
            result.solar += 1
        if methods:
            record["fill"] = dict(sorted(methods.items()))
            record["fill_kwh"] = {k: v for k, v in sorted(added.items()) if v}
        if causes:
            record["fill_causes"] = sorted(causes)
        elif "fill_causes" in record:
            record.pop("fill_causes")

    # 5: evaluate the whole series again.
    pools = result.pools
    for index, record in enumerate(records):
        start = datetime.fromisoformat(record["start"])
        solar_kwh = record.get("solar_kwh")
        local = start.astimezone(tz).date()
        before = pools.as_dict()
        fresh = evaluate(
            QuarterInput(
                start=start,
                minutes=float(record["minutes"]),
                import_kwh=float(record.get("import_kwh") or 0.0),
                export_kwh=float(record.get("export_kwh") or 0.0),
                charge_kwh=float(record.get("charge_kwh") or 0.0),
                discharge_kwh=float(record.get("discharge_kwh") or 0.0),
                solar_kwh=None if solar_kwh is None else float(solar_kwh),
                market=record.get("market"),
                coverage=float(record["coverage"]),
                stored_kwh=record.get("stored_kwh"),
                daylight=bool(record["daylight"]),
                billed_market=record.get("billed_market"),
            ),
            tariffs_for(local),
            pools,
            days_in_month(local),
        )
        status = measured_from_counters(record)
        record.update({k: v for k, v in fresh.items() if k not in KEEP_FROM_OLD})
        record["pools"] = before
        record["status"] = status
        if status == STATUS_ESTIMATED:
            record["estimated"] = True
        else:
            record.pop("estimated", None)
        records[index] = record
    result.pools = pools
    return result
