"""Plan against execution per quarter (scan #10)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from zephyr_core.plan_check import checks, summary
from zephyr_core.plan_execution import QuarterActions, add_to_day, day_actions, stronger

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


def test_n_on_an_empty_battery_that_the_plan_expected_is_not_a_miss() -> None:
    """3-12: a new plan emptied the battery by 20:00 on purpose and said N there (it costs the same
    as H). The engine reports ``empty``: that is what the plan expected, not a deviation."""
    q = QuarterActions()
    q.add(T0, "N", "empty", True)
    t = T0
    for _ in range(89):
        t += timedelta(seconds=10)
        q.add(t, "N", "empty", True)
    record = q.take(T0)
    assert record["plan_other_s"] == 0 and record["plan_idle_s"] == 890
    day: dict[str, float] = {}
    add_to_day(day, record)
    assert day_actions(day)["N"] == {"quarters": 1, "not_executed": 0, "why": {}}


def test_a_later_plan_that_changed_the_quarter_is_counted() -> None:
    """The day-ahead plan said N at 20:00, the plan at 20:00 said H: one quarter changed."""
    day: dict[str, float] = {}
    add_to_day(day, {"ahead_action": "N", "plan_start_action": "H", "plan_action": "H", "plan_seconds": 900, "plan_other_s": 0})
    add_to_day(day, {"ahead_action": "N", "plan_start_action": "N", "plan_action": "N", "plan_seconds": 900, "plan_other_s": 0})
    add_to_day(day, {"ahead_action": "X", "plan_start_action": "H", "plan_action": "H", "plan_seconds": 900, "plan_other_s": 0})
    items = checks({"2026-12-03": day}, datetime(2026, 12, 3).date(), datetime(2026, 12, 3).date())
    assert items[0]["plan_changed"] == {"quarters": 2, "how": {"N→H": 1, "X→H": 1}, "why": {"unknown": 2}}
    assert summary(items)["plan_changed"] == 2


def test_the_reason_of_a_changed_quarter_is_counted() -> None:
    """Why the plan that changed a quarter ran: per day and over several days."""
    day: dict[str, float] = {}
    base = {"plan_action": "H", "plan_seconds": 900, "plan_other_s": 0}
    add_to_day(day, {**base, "ahead_action": "N", "plan_start_action": "H", "plan_changed_why": "prices"})
    add_to_day(day, {**base, "ahead_action": "N", "plan_start_action": "H", "plan_changed_why": "prices"})
    add_to_day(day, {**base, "ahead_action": "L", "plan_start_action": "H", "plan_changed_why": "settings"})
    add_to_day(day, {**base, "ahead_action": "X", "plan_start_action": "H"})  # from before this version
    add_to_day(day, {**base, "ahead_action": "H", "plan_start_action": "H", "plan_changed_why": "replan"})  # not changed
    d = datetime(2026, 12, 3).date()
    items = checks({"2026-12-03": day}, d, d)
    assert items[0]["plan_changed"]["how"] == {"N→H": 2, "L→H": 1, "X→H": 1}
    assert items[0]["plan_changed"]["why"] == {"prices": 2, "settings": 1, "unknown": 1}
    assert summary(items)["plan_changed_why"] == {"prices": 2, "settings": 1, "unknown": 1}


def test_a_stronger_reason_wins() -> None:
    assert stronger(None, "replan") == "replan"
    assert stronger("replan", "prices") == "prices"
    assert stronger("settings", "prices") == "settings"
    assert stronger("forecast", "replan") == "forecast"
