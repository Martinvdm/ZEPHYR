"""Plan against reality (B38): what the day-ahead plan expected next to what happened.

The planner keeps, per quarter of tomorrow, what its plan expects (use without the excluded
load, solar, grid import and export, cost, SOC at the end of the quarter). Every new plan
overwrites tomorrow's expectations; at midnight the day starts and they are fixed: the
plan as it stood at the end of the day before. The cost log stores them with each quarter
(``ahead_*``) and adds them, with the matching measured values, to the day totals, so a
day can be compared over the same quarters.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, date, tzinfo
from typing import Any, Final

from . import plan_execution
from .forecast_plan import PlanOutcome, slot_cost, slot_export_kwh, slot_import_kwh

AHEAD_KEYS: Final = ("load", "excluded", "solar", "import", "export", "cost", "soc")
"""Expected values per quarter; ``soc`` in %, ``cost`` in € (grid only, no wear), the rest kWh."""

DAY_PAIRS: Final = (
    ("ahead_load_kwh", "ahead_actual_load_kwh"),
    ("ahead_solar_kwh", "ahead_actual_solar_kwh"),
    ("ahead_import_kwh", "ahead_actual_import_kwh"),
    ("ahead_export_kwh", "ahead_actual_export_kwh"),
    ("ahead_cost", "ahead_actual_cost"),
)
"""Day-total fields: expected and measured, over the quarters that have both."""

ABS_FIELDS: Final = ("ahead_load_abs_err", "ahead_solar_abs_err")


def expectations(outcome: PlanOutcome, day: date, tz: tzinfo) -> dict[str, dict[str, Any]]:
    """Expected values per quarter (UTC ISO start) of local ``day``; indicative slots left out."""
    bat = outcome.battery
    out: dict[str, dict[str, Any]] = {}
    actions = list(outcome.plan.actions)
    for i, (slot, step) in enumerate(zip(outcome.slots, outcome.plan.steps, strict=False)):
        action = actions[i] if i < len(actions) else None
        if slot.indicative or slot.start.astimezone(tz).date() != day:
            continue
        item: dict[str, Any] = {
            "load": round(slot.load_kwh, 3),
            "excluded": round(slot.excluded_kwh, 3),
            "solar": round(slot.solar_kwh, 3),
            "import": round(slot_import_kwh(slot, step), 3),  # with the excluded load from the grid
            "export": round(slot_export_kwh(slot, step), 3),
            "cost": round(slot_cost(slot, step), 5),
        }
        if action is not None:
            item["action"] = action.value
        if bat is not None and bat.capacity_kwh > 0:
            item["soc"] = round(bat.floor + step.energy_after / bat.capacity_kwh * 100, 1)
        out[slot.start.astimezone(UTC).isoformat()] = item
    return out


def record_fields(expected: Mapping[str, Any] | None) -> dict[str, Any]:
    """Fields for a cost-log quarter from its expectation (empty without one)."""
    if not expected:
        return {}
    fields: dict[str, Any] = {f"ahead_{key}": expected[key] for key in ("cost", "soc", "action") if key in expected}
    for key in ("load", "excluded", "solar", "import", "export"):
        if key in expected:
            fields[f"ahead_{key}_kwh"] = expected[key]
    return fields


def add_to_day(day: dict[str, float], record: Mapping[str, Any]) -> None:
    """Add a quarter's expectation and the matching measured values to a day total.

    Only quarters with an expectation count; measured load = house without the excluded
    load (as the planner plans it); solar and cost only when they were measured. Also what the
    engine did with the plan's action (scan #10, ``plan_execution``).
    """
    plan_execution.add_to_day(day, record)
    if record.get("ahead_load_kwh") is None:
        return
    day["ahead_quarters"] = day.get("ahead_quarters", 0) + 1
    house = record.get("house_kwh")
    if house is not None:
        actual = float(house) - float(record.get("excluded_kwh") or 0.0)
        expected = float(record["ahead_load_kwh"])
        _add(day, "ahead_load_kwh", expected)
        _add(day, "ahead_actual_load_kwh", actual)
        _add(day, "ahead_load_abs_err", abs(actual - expected))
    if record.get("solar_kwh") is not None and record.get("ahead_solar_kwh") is not None:
        actual, expected = float(record["solar_kwh"]), float(record["ahead_solar_kwh"])
        _add(day, "ahead_solar_kwh", expected)
        _add(day, "ahead_actual_solar_kwh", actual)
        _add(day, "ahead_solar_abs_err", abs(actual - expected))
    # In shadow mode the plan is ZEPHYR's, the sets are driven by another system: compare with
    # what ZEPHYR's twin did (``twin``), not with the measured grid and SOC.
    twin = record.get("twin") if isinstance(record.get("twin"), Mapping) else None
    if twin is not None:
        day["ahead_twin_quarters"] = day.get("ahead_twin_quarters", 0) + 1
    flows = {key: float((twin or record).get(f"{key}_kwh") or 0.0) for key in ("import", "export")}
    for key in ("import", "export"):
        if record.get(f"ahead_{key}_kwh") is not None:
            _add(day, f"ahead_{key}_kwh", float(record[f"ahead_{key}_kwh"]))
            _add(day, f"ahead_actual_{key}_kwh", flows[key])
    if record.get("cost") is not None and record.get("ahead_cost") is not None:
        cost = float(record["cost"])
        if twin is not None:
            # The same quarter with the twin's grid flows: the difference at the quarter's prices.
            buy, sell = float(record.get("buy") or 0.0), float(record.get("sell") or 0.0)
            cost += (flows["import"] - float(record.get("import_kwh") or 0.0)) * buy
            cost -= (flows["export"] - float(record.get("export_kwh") or 0.0)) * sell
        _add(day, "ahead_cost", float(record["ahead_cost"]))
        _add(day, "ahead_actual_cost", cost)
    if record.get("ahead_soc") is not None:
        day["ahead_soc_end"] = float(record["ahead_soc"])
        soc = twin.get("soc") if twin is not None else record.get("soc")
        if soc is not None:
            day["ahead_actual_soc_end"] = float(soc)


def _add(day: dict[str, float], key: str, value: float) -> None:
    day[key] = round(day.get(key, 0.0) + value, 5)


def day_check(day: str, total: Mapping[str, Any]) -> dict[str, Any] | None:
    """Plan against reality for one day total (None when the day had no expectations nor plan actions)."""
    actions = plan_execution.day_actions(total)
    if not total.get("ahead_quarters") and not actions and not total.get("plan_changed"):
        return None
    out: dict[str, Any] = {"date": day, "quarters": int(total.get("ahead_quarters", 0)), "of": int(total.get("quarters", 0))}
    if total.get("ahead_twin_quarters"):
        out["against_twin"] = int(total["ahead_twin_quarters"])  # quarters compared with ZEPHYR's twin (shadow)
    if actions:
        out["actions"] = actions
    changes = plan_execution.day_changes(total)
    if changes is not None:
        out["plan_changed"] = changes  # quarters a later plan changed against the day-ahead plan
    for expected_key, actual_key in DAY_PAIRS:
        name = expected_key.removeprefix("ahead_").removesuffix("_kwh")
        if expected_key in total:
            expected, actual = float(total[expected_key]), float(total.get(actual_key, 0.0))
            out[name] = {"expected": round(expected, 3), "actual": round(actual, 3), "diff": round(actual - expected, 3)}
    for key in ABS_FIELDS:
        if key in total:
            out[key.removeprefix("ahead_")] = round(float(total[key]), 3)
    if "ahead_soc_end" in total:
        out["soc_end"] = {"expected": total["ahead_soc_end"], "actual": total.get("ahead_actual_soc_end")}
    return out


def checks(days: Mapping[str, Mapping[str, Any]], first: date, last: date) -> list[dict[str, Any]]:
    """Plan against reality per day from ``first`` to ``last`` (days without expectations left out)."""
    out = []
    for key in sorted(days):
        if first.isoformat() <= key <= last.isoformat():
            item = day_check(key, days[key])
            if item is not None:
                out.append(item)
    return out


def summary(items: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Totals over several days: expected, actual and mean absolute error per day."""
    out: dict[str, Any] = {"days": len(items)}
    for name in ("load", "solar", "import", "export", "cost"):
        rows = [i[name] for i in items if name in i]
        if rows:
            expected = sum(r["expected"] for r in rows)
            actual = sum(r["actual"] for r in rows)
            out[name] = {
                "expected": round(expected, 3),
                "actual": round(actual, 3),
                "diff": round(actual - expected, 3),
                "mean_abs_day": round(sum(abs(r["diff"]) for r in rows) / len(rows), 3),
            }
    changed = sum(int((i.get("plan_changed") or {}).get("quarters", 0)) for i in items)
    if changed:
        out["plan_changed"] = changed
        why: dict[str, int] = {}
        for item in items:
            for reason, n in ((item.get("plan_changed") or {}).get("why") or {}).items():
                why[reason] = why.get(reason, 0) + int(n)
        if why:
            out["plan_changed_why"] = dict(sorted(why.items(), key=lambda kv: -kv[1]))
    actions: dict[str, Any] = {}
    for item in items:
        for action, a in (item.get("actions") or {}).items():
            total = actions.setdefault(action, {"quarters": 0, "not_executed": 0, "why": {}})
            total["quarters"] += a["quarters"]
            total["not_executed"] += a["not_executed"]
            for reason, seconds in a["why"].items():
                total["why"][reason] = total["why"].get(reason, 0) + seconds
    if actions:
        for a in actions.values():
            a["why"] = dict(sorted(a["why"].items(), key=lambda kv: -kv[1]))
        out["actions"] = actions
    return out


def consumer_check(
    day: str,
    consumers: Sequence[tuple[str, str]],
    expected: Mapping[str, Mapping[str, float]],
    measured: Mapping[str, Mapping[str, Sequence[float]]],
) -> list[dict[str, Any]]:
    """Per consumer on the outdoor temperature (id, kind): the kWh forecast for ``day`` against the
    kWh its counters measured (``measured``: id -> day -> [degree days, kWh], as learned at night)."""
    out: list[dict[str, Any]] = []
    for consumer_id, kind in consumers:
        exp = (expected.get(consumer_id) or {}).get(day)
        row = (measured.get(consumer_id) or {}).get(day)
        actual = None if not row or len(row) < 2 else float(row[1])
        if exp is None and actual is None:
            continue
        item: dict[str, Any] = {"id": consumer_id, "kind": kind, "expected": exp, "actual": actual}
        if exp is not None and actual is not None:
            item["diff"] = round(actual - float(exp), 3)
        if row:
            item["degree_days"] = row[0]
        out.append(item)
    return out


def consumer_summary(items: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Over several days, per consumer: the days with both values, their totals and the mean absolute error per day."""
    out: dict[str, dict[str, Any]] = {}
    for item in items:
        for c in item.get("consumers") or []:
            if "diff" not in c:
                continue
            total = out.setdefault(c["id"], {"days": 0, "expected": 0.0, "actual": 0.0, "abs": 0.0})
            total["days"] += 1
            total["expected"] += float(c["expected"])
            total["actual"] += float(c["actual"])
            total["abs"] += abs(float(c["diff"]))
    return {
        k: {
            "days": t["days"],
            "expected": round(t["expected"], 3),
            "actual": round(t["actual"], 3),
            "diff": round(t["actual"] - t["expected"], 3),
            "mean_abs_day": round(t["abs"] / t["days"], 3),
        }
        for k, t in out.items()
    }
