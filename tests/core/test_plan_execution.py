"""Plan against execution per quarter (scan #10)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from zephyr_core.plan_check import checks, summary
from zephyr_core.plan_execution import QuarterActions, add_to_day, day_actions

T0 = datetime(2026, 12, 2, 1, 0, tzinfo=UTC)


def _steps(q: QuarterActions, start: datetime, seconds: int, action: str | None, reason: str, step: int = 10) -> datetime:
    t = start
    for _ in range(seconds // step):
        t += timedelta(seconds=step)
        q.add(t, action, reason)
    return t


def test_quarter_with_l_asked_but_full() -> None:
    q = QuarterActions()
    q.add(T0, "L", "plan_charge")
    t = _steps(q, T0, 300, "L", "plan_charge")
    t = _steps(q, t, 590, "L", "full")
    record = q.take(T0)
    assert record["plan_action"] == "L" and record["plan_seconds"] == 890
    assert record["plan_reasons"] == {"full": 590, "plan_charge": 300}
    assert record["plan_other_s"] == 590
    assert q.take(T0) == {}  # taken once


def test_no_plan_and_gaps_count_nothing() -> None:
    q = QuarterActions()
    q.add(T0, None, "delivering")
    _steps(q, T0, 300, None, "delivering")
    assert q.take(T0) == {}
    q.add(T0 + timedelta(minutes=5), "N", "delivering")
    q.add(T0 + timedelta(minutes=10), "N", "delivering")  # a 5-minute gap counts 30 s
    assert q.take(T0)["plan_seconds"] == 30


def test_day_totals_count_quarters_not_executed_and_why() -> None:
    day: dict[str, float] = {}
    add_to_day(day, {"plan_action": "L", "plan_seconds": 900, "plan_reasons": {"full": 600, "plan_charge": 300}, "plan_other_s": 600})
    add_to_day(day, {"plan_action": "L", "plan_seconds": 900, "plan_reasons": {"plan_charge": 800, "full": 100}, "plan_other_s": 100})
    add_to_day(day, {"plan_action": "X", "plan_seconds": 900, "plan_reasons": {"empty": 900}, "plan_other_s": 900})
    add_to_day(day, {"plan_action": "N", "plan_seconds": 900, "plan_reasons": {"delivering": 900}, "plan_other_s": 0})
    add_to_day(day, {"house_kwh": 0.2})  # no plan action
    actions = day_actions(day)
    assert actions["L"] == {"quarters": 2, "not_executed": 1, "why": {"full": 600}}
    assert actions["X"] == {"quarters": 1, "not_executed": 1, "why": {"empty": 900}}
    assert actions["N"] == {"quarters": 1, "not_executed": 0, "why": {}}
    items = checks({"2026-12-02": day}, datetime(2026, 12, 2).date(), datetime(2026, 12, 2).date())
    assert items[0]["actions"]["L"]["not_executed"] == 1  # also without a day-ahead plan
    assert summary(items)["actions"]["X"]["why"] == {"empty": 900}
