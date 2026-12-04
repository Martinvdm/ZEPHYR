"""Plan against execution per quarter (scan #10, B38): what the plan asked and what the engine did.

Plan against reality (``plan_check``) compares energy and cost. Whether a deviation came from the
plan or from the engine not doing what the plan asked ("L asked, but full"; "X asked, but paused")
was not visible. The control adds every step's seconds to the quarter, by the plan's action and
the engine's reason; the cost log stores per quarter the action, the top reasons and the seconds
the engine did something else, and the day totals count per action the quarters not executed and
why. In shadow mode it is what ZEPHYR would have done.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

QUARTER: Final = timedelta(minutes=15)
MAX_STEP_S: Final = 30.0
"""A step counts for at most this long (a gap in the P1 is not the reason of the step before)."""
KEEP: Final = 8
"""Quarters kept that the cost log has not taken yet."""

EXECUTING: Final[dict[str, frozenset[str]]] = {
    "L": frozenset({"plan_charge"}),
    "X": frozenset({"plan_export"}),
    "N": frozenset({"delivering", "charging_solar", "charging_solar_skipped", "idle_small", "switching"}),
    "H": frozenset({"plan_hold", "charging_solar", "charging_solar_skipped", "idle_small"}),
    "H0": frozenset({"plan_hold_export", "plan_hold", "idle_small"}),
}
"""Reasons that carry out the plan's action; any other reason is the engine doing something else."""

IDLE_KWH: Final = 0.01
"""A plan step that moves less than this (N or X with an empty battery, L with a full one) expects nothing."""
NOT_EXECUTED_SHARE: Final = 0.5

# Why a plan ran, strongest first: a run asked for twice keeps the strongest reason.
# settings: a setting, the mode or the maximum power changed; prices: new prices; forecast: a
# new solar forecast; start: the first plan after a (re)start; replan: the quarter or minute run.
CHANGE_REASONS: Final = ("settings", "prices", "forecast", "start", "replan")


def stronger(a: str | None, b: str) -> str:
    """The stronger of two plan-run reasons (``CHANGE_REASONS`` order)."""
    if a is None or a not in CHANGE_REASONS:
        return b
    return a if CHANGE_REASONS.index(a) <= CHANGE_REASONS.index(b) else b


"""A quarter counts as not executed when the engine did something else this share of the time or more."""


def quarter_start(moment: datetime) -> datetime:
    utc = moment.astimezone(UTC)
    return utc.replace(minute=utc.minute - utc.minute % 15, second=0, microsecond=0)


class QuarterActions:
    """Seconds per (plan action, reason) per quarter, until the cost log takes them."""

    def __init__(self) -> None:
        self._quarters: dict[datetime, defaultdict[tuple[str, str, bool], float]] = {}
        self._last: datetime | None = None

    def add(self, moment: datetime, action: str | None, reason: str, idle: bool = False) -> None:
        """A step at ``moment``; it counts from the step before (at most ``MAX_STEP_S``).

        ``idle``: the plan valid now expects no energy from this action (N or X with an empty
        battery, L with a full one). Another reason is then no deviation from the plan."""
        last, self._last = self._last, moment
        if action is None or last is None:
            return
        seconds = min(max((moment - last).total_seconds(), 0.0), MAX_STEP_S)
        if seconds <= 0:
            return
        self._quarters.setdefault(quarter_start(moment), defaultdict(float))[(action, reason, idle)] += seconds
        while len(self._quarters) > KEEP:
            del self._quarters[min(self._quarters)]

    def take(self, start: datetime) -> dict[str, Any]:
        """Fields for the cost-log quarter starting at ``start`` (empty without a plan); forgets it."""
        counts = self._quarters.pop(quarter_start(start), None)
        return fields(counts) if counts else {}


def fields(counts: Mapping[tuple[str, str, bool], float]) -> dict[str, Any]:
    by_action: defaultdict[str, float] = defaultdict(float)
    for (action, _, _), seconds in counts.items():
        by_action[action] += seconds
    action = max(by_action, key=lambda a: by_action[a])
    reasons: defaultdict[str, float] = defaultdict(float)
    executing = EXECUTING.get(action, frozenset())
    other = idle_s = 0.0
    for (a, reason, idle), seconds in counts.items():
        if a != action:
            continue
        reasons[reason] += seconds
        if idle:
            idle_s += seconds
        elif reason not in executing:
            other += seconds
    out = {
        "plan_action": action,
        "plan_seconds": round(sum(reasons.values())),
        "plan_reasons": {r: round(s) for r, s in sorted(reasons.items(), key=lambda kv: -kv[1])[:3]},
        "plan_other_s": round(other),
    }
    if idle_s:
        out["plan_idle_s"] = round(idle_s)  # the plan expected nothing then: no deviation
    return out


def add_to_day(day: dict[str, float], record: Mapping[str, Any]) -> None:
    """Per action: quarters, quarters not executed and, for those, the seconds per other reason.

    Also ``plan_changed``: quarters whose action at the start of the quarter differs from the
    day-ahead plan, and why the last plan that changed it ran (``plan_why_<reason>``, see
    ``CHANGE_REASONS``)."""
    ahead, start = record.get("ahead_action"), record.get("plan_start_action")
    if ahead and start and ahead != start:
        _add(day, "plan_changed", 1)
        _add(day, f"plan_changed_{ahead}_{start}", 1)
        _add(day, f"plan_why_{record.get('plan_changed_why') or 'unknown'}", 1)
    action = record.get("plan_action")
    if not action or not record.get("plan_seconds"):
        return
    _add(day, f"exec_{action}_quarters", 1)
    seconds, other = float(record["plan_seconds"]), float(record.get("plan_other_s") or 0.0)
    if other < seconds * NOT_EXECUTED_SHARE:
        return
    _add(day, f"exec_{action}_missed", 1)
    executing = EXECUTING.get(action, frozenset())
    for reason, s in (record.get("plan_reasons") or {}).items():
        if reason not in executing:
            _add(day, f"exec_{action}_why_{reason}", float(s))


def day_changes(total: Mapping[str, Any]) -> dict[str, Any] | None:
    """For plan_check: how many quarters a later plan changed against the day-ahead plan, and how."""
    changed = int(total.get("plan_changed", 0))
    if not changed:
        return None
    prefix = "plan_changed_"
    how = {k.removeprefix(prefix).replace("_", "→"): int(v) for k, v in total.items() if k.startswith(prefix)}
    out: dict[str, Any] = {"quarters": changed, "how": dict(sorted(how.items(), key=lambda kv: -kv[1]))}
    why = {k.removeprefix("plan_why_"): int(v) for k, v in total.items() if k.startswith("plan_why_")}
    if why:
        out["why"] = dict(sorted(why.items(), key=lambda kv: -kv[1]))
    return out


def day_actions(total: Mapping[str, Any]) -> dict[str, Any]:
    """For plan_check: per action the quarters, those not executed and why (seconds, most first)."""
    out: dict[str, Any] = {}
    for action in EXECUTING:
        quarters = int(total.get(f"exec_{action}_quarters", 0))
        if not quarters:
            continue
        prefix = f"exec_{action}_why_"
        why = {k.removeprefix(prefix): round(float(v)) for k, v in total.items() if k.startswith(prefix)}
        out[action] = {
            "quarters": quarters,
            "not_executed": int(total.get(f"exec_{action}_missed", 0)),
            "why": dict(sorted(why.items(), key=lambda kv: -kv[1])),
        }
    return out


def _add(day: dict[str, float], key: str, value: float) -> None:
    day[key] = round(day.get(key, 0.0) + value, 3)
