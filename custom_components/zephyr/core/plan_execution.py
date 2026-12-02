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

NOT_EXECUTED_SHARE: Final = 0.5
"""A quarter counts as not executed when the engine did something else this share of the time or more."""


def quarter_start(moment: datetime) -> datetime:
    utc = moment.astimezone(UTC)
    return utc.replace(minute=utc.minute - utc.minute % 15, second=0, microsecond=0)


class QuarterActions:
    """Seconds per (plan action, reason) per quarter, until the cost log takes them."""

    def __init__(self) -> None:
        self._quarters: dict[datetime, defaultdict[tuple[str, str], float]] = {}
        self._last: datetime | None = None

    def add(self, moment: datetime, action: str | None, reason: str) -> None:
        """A step at ``moment``; it counts from the step before (at most ``MAX_STEP_S``)."""
        last, self._last = self._last, moment
        if action is None or last is None:
            return
        seconds = min(max((moment - last).total_seconds(), 0.0), MAX_STEP_S)
        if seconds <= 0:
            return
        self._quarters.setdefault(quarter_start(moment), defaultdict(float))[(action, reason)] += seconds
        while len(self._quarters) > KEEP:
            del self._quarters[min(self._quarters)]

    def take(self, start: datetime) -> dict[str, Any]:
        """Fields for the cost-log quarter starting at ``start`` (empty without a plan); forgets it."""
        counts = self._quarters.pop(quarter_start(start), None)
        return fields(counts) if counts else {}


def fields(counts: Mapping[tuple[str, str], float]) -> dict[str, Any]:
    by_action: defaultdict[str, float] = defaultdict(float)
    for (action, _), seconds in counts.items():
        by_action[action] += seconds
    action = max(by_action, key=lambda a: by_action[a])
    reasons: defaultdict[str, float] = defaultdict(float)
    for (a, reason), seconds in counts.items():
        if a == action:
            reasons[reason] += seconds
    executing = EXECUTING.get(action, frozenset())
    seconds = sum(reasons.values())
    other = sum(s for r, s in reasons.items() if r not in executing)
    return {
        "plan_action": action,
        "plan_seconds": round(seconds),
        "plan_reasons": {r: round(s) for r, s in sorted(reasons.items(), key=lambda kv: -kv[1])[:3]},
        "plan_other_s": round(other),
    }


def add_to_day(day: dict[str, float], record: Mapping[str, Any]) -> None:
    """Per action: quarters, quarters not executed and, for those, the seconds per other reason."""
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
