"""The plan as the panel shows it (SPEC-ui §3.2, UI-2)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from zephyr_core.forecast_plan import QUARTER, BatteryInput, build_horizon, horizon_markets, make_plan, market_slots
from zephyr_core.plan_view import local_midnight, past_action, plan_quarters, plan_view
from zephyr_core.planner import PlannerSettings

TZ = ZoneInfo("Europe/Amsterdam")
BAT = BatteryInput(capacity_kwh=11.04, soc=50.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4, buffer=10.0)


def _raw(day: datetime, prices: list[float]) -> list[dict[str, Any]]:
    start = day.astimezone(UTC)
    return [{"start": start + timedelta(hours=i), "end": start + timedelta(hours=i + 1), "value": v} for i, v in enumerate(prices)]


def _fns() -> dict[str, Any]:
    return {
        "buy": lambda t, m: m + 0.12,
        "sell": lambda t, m, day: m + (0.01 if day else 0.0),
        "daylight": lambda t: 8 <= t.astimezone(TZ).hour < 17,
    }


def _outcome(prices: list[Any], now: datetime) -> Any:
    markets = horizon_markets(prices, now, TZ)
    slots = build_horizon(
        markets,
        now,
        buy=lambda t, m: m + 0.12,
        sell=lambda t, m, d: m,
        load=lambda t, a: 0.1,
        solar=lambda t: 0.0,
        daylight=lambda t: False,
    )
    return make_plan(slots, BAT, now, PlannerSettings())


def test_today_from_midnight_with_past_prices_and_plan_from_now() -> None:
    today = datetime(2026, 11, 26, tzinfo=TZ)
    day = [0.05] * 6 + [0.15] * 11 + [0.40] * 4 + [0.15] * 3
    prices = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(today + timedelta(days=1), day)})
    now = today + timedelta(hours=20, minutes=7)
    outcome = _outcome(prices, now)
    quarters = plan_quarters(outcome, prices, now, TZ, **_fns())

    assert len(quarters) == 192
    assert quarters[0]["start"] == today.astimezone(UTC).isoformat()
    first_planned = 80  # 20:00
    assert all(q["past"] for q in quarters[:first_planned])
    assert not any(q["past"] for q in quarters[first_planned:])
    past = quarters[10]  # 02:30, from the price sensor only
    assert past["market"] == pytest.approx(0.05)
    assert past["buy"] == pytest.approx(0.17)
    assert past["action"] is None and past["soc"] is None
    assert quarters[40]["sell"] == pytest.approx(0.16)  # 10:00: daylight
    now_q = quarters[first_planned]
    assert now_q["action"] in ("charge", "hold", "deliver", "export")
    assert now_q["soc"] is not None and 20.0 <= now_q["soc"] <= 95.0  # never below min + buffer
    assert now_q["buy"] == pytest.approx(0.52)
    assert quarters[-1]["start"] == (datetime(2026, 11, 28, tzinfo=TZ) - QUARTER).astimezone(UTC).isoformat()


def test_without_tomorrow_the_indicative_pattern_is_marked() -> None:
    today = datetime(2026, 11, 26, tzinfo=TZ)
    prices = market_slots({"raw_today": _raw(today, [0.10 + h / 100 for h in range(24)]), "raw_tomorrow": []})
    now = today + timedelta(hours=9)
    quarters = plan_quarters(_outcome(prices, now), prices, now, TZ, **_fns())
    assert len(quarters) == 192
    assert not any(q["indicative"] for q in quarters[:96])
    assert all(q["indicative"] for q in quarters[96:])


def test_without_plan_only_prices() -> None:
    today = datetime(2026, 11, 26, tzinfo=TZ)
    prices = market_slots({"raw_today": _raw(today, [0.2] * 24), "raw_tomorrow": []})
    now = today + timedelta(hours=12)
    view = plan_view(None, prices, now, TZ, **_fns(), tomorrow_known_at=None, reason=None)
    assert view["state"] is None and view["blocks"] == []
    quarters = view["quarters"]
    assert len(quarters) == 192
    assert quarters[0]["buy"] == pytest.approx(0.32)
    assert quarters[100]["market"] is None  # tomorrow unknown and no plan


@pytest.mark.parametrize(("day", "count"), [(datetime(2026, 3, 29, tzinfo=TZ), 92 + 96), (datetime(2026, 10, 25, tzinfo=TZ), 100 + 96)])
def test_dst_days_have_92_or_100_quarters(day: datetime, count: int) -> None:
    now = day + timedelta(hours=12)
    assert local_midnight(now, TZ) == day.astimezone(UTC)
    assert len(plan_quarters(None, [], now, TZ, **_fns())) == count


def test_view_carries_blocks_reason_and_known_at() -> None:
    today = datetime(2026, 11, 26, tzinfo=TZ)
    day = [0.05] * 6 + [0.40] * 18
    prices = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(today + timedelta(days=1), day)})
    now = today + timedelta(hours=14)
    known = today + timedelta(hours=13, minutes=12)
    view = plan_view(_outcome(prices, now), prices, now, TZ, **_fns(), tomorrow_known_at=known, reason={"nl": "x", "en": "y"})
    assert view["state"] == "active"
    assert view["soc_now"] == 50.0
    assert view["tomorrow_known_at"] == known.astimezone(UTC).isoformat()
    assert view["reason"] == {"nl": "x", "en": "y"}
    assert view["blocks"] and {"action", "start", "end", "kwh", "price", "indicative"} <= set(view["blocks"][0])
    assert any(b["action"] == "charge" for b in view["blocks"])  # cheap night tomorrow


@pytest.mark.parametrize(
    ("record", "action"),
    [
        ({"charge_kwh": 0.6, "discharge_kwh": 0.0}, "charge"),
        ({"charge_kwh": 0.0, "discharge_kwh": 0.2}, "deliver"),
        ({"charge_kwh": 0.0, "discharge_kwh": 0.6, "export_kwh": 0.4, "plan_action": "X"}, "export"),
        ({"charge_kwh": 0.0, "discharge_kwh": 0.6, "export_kwh": 0.4, "plan_action": "N"}, "deliver"),
        ({"charge_kwh": 0.01, "discharge_kwh": 0.02}, "hold"),
        ({"charge_kwh": None, "discharge_kwh": None}, "hold"),
    ],
)
def test_past_action_from_the_cost_log(record: dict[str, Any], action: str) -> None:
    assert past_action(record) == action


def test_past_quarters_from_the_cost_log() -> None:
    today = datetime(2026, 11, 26, tzinfo=TZ)
    prices = market_slots({"raw_today": _raw(today, [0.2] * 24), "raw_tomorrow": []})
    now = today + timedelta(hours=1, minutes=5)
    q0 = today.astimezone(UTC)
    history = {
        q0: {
            "market": 0.18,
            "buy": 0.31,
            "sell": 0.18,
            "charge_kwh": 0.6,
            "discharge_kwh": 0.0,
            "soc": 52.5,
            "solar_kwh": 0.0,
            "house_kwh": 0.1,
        },
        q0 + QUARTER: {
            "market": None,
            "buy": None,
            "sell": None,
            "charge_kwh": 0.0,
            "discharge_kwh": 0.2,
            "soc": 51.0,
            "solar_kwh": 0.3,
            "house_kwh": 0.5,
            "excluded_kwh": 0.2,
        },
        q0 + 5 * QUARTER: {"charge_kwh": 0.0, "discharge_kwh": 0.2, "soc": 40.0},  # not past yet: ignored
    }
    quarters = plan_quarters(None, prices, now, TZ, **_fns(), history=history)
    first, second, third = quarters[0], quarters[1], quarters[2]
    assert (first["action"], first["soc"], first["buy"], first["load"]) == ("charge", 52.5, 0.31, 0.1)
    assert second["action"] == "deliver" and second["soc"] == 51.0
    # The cost log's house includes the air conditioner; the panel gets them apart, like the planner (B41).
    assert (second["load"], second["excluded"]) == (0.3, 0.2)
    assert first["excluded"] is None
    assert second["market"] == pytest.approx(0.2) and second["buy"] == pytest.approx(0.32)  # price from the sensor
    assert third["action"] is None  # no record (HA was off)
    assert quarters[4]["past"] is False and quarters[5]["action"] is None


def test_future_quarters_carry_the_excluded_load() -> None:
    today = datetime(2026, 11, 26, tzinfo=TZ)
    now = today + timedelta(hours=12)
    prices = market_slots({"raw_today": _raw(today, [0.2] * 24), "raw_tomorrow": []})
    slots = build_horizon(
        horizon_markets(prices, now, TZ),
        now,
        buy=lambda t, m: m + 0.12,
        sell=lambda t, m, d: m,
        load=lambda t, a: 0.1,
        solar=lambda t: 0.3,
        daylight=lambda t: True,
        excluded=lambda t, a: 0.05,
    )
    outcome = make_plan(slots, BAT, now, PlannerSettings())
    quarters = plan_quarters(outcome, prices, now, TZ, **_fns())
    future = [q for q in quarters if not q["past"] and q["action"] is not None]
    assert future and all((q["solar"], q["load"], q["excluded"]) == (0.3, 0.1, 0.05) for q in future)


def test_surplus_at_a_negative_export_price_is_curtailed_or_costs() -> None:
    """SPEC-ui-planner §4.2: what the planner expects for spilled solar at a negative export price."""
    from zephyr_core.plan_view import _surplus

    assert _surplus(0.05, 0.6, curtail=False) == {"curtail_kwh": 0.0, "export_cost": 0.0}
    assert _surplus(-0.04, 0.6, curtail=True) == {"curtail_kwh": 0.6, "export_cost": 0.0}
    assert _surplus(-0.04, 0.6, curtail=False) == {"curtail_kwh": 0.0, "export_cost": 0.024}
    assert _surplus(-0.04, 0.0, curtail=False) == {"curtail_kwh": 0.0, "export_cost": 0.0}


def test_planner_step_reports_the_spilled_solar() -> None:
    from zephyr_core.planner import Action, Battery, Slot, step

    battery = Battery(capacity_kwh=10.0, charge_kw=2.4, deliver_kw=2.4, eta_in=1.0, eta_out=1.0)
    slot = Slot(hours=0.25, buy=0.3, sell=-0.05, load_kwh=0.1, solar_kwh=1.0)
    full = step(slot, battery, 10.0, Action.HOLD)
    assert full.spill == pytest.approx(0.9) and full.cost == pytest.approx(0.045)
    curtailed = step(slot, battery, 10.0, Action.HOLD, curtail=True)
    assert curtailed.spill == pytest.approx(0.9) and curtailed.cost == pytest.approx(0.0)
    # 0.9 kWh surplus in a quarter is 3.6 kW: the set takes 2.4 kW (0.6 kWh), the rest spills.
    assert step(slot, battery, 5.0, Action.HOLD).spill == pytest.approx(0.3)


def test_charging_from_the_grid_and_solar_together_stays_within_the_charge_power() -> None:
    """Closed-loop backtest 1-12: in L with solar the model charged the surplus plus the full 2.4 kW."""
    from zephyr_core.planner import Action, Battery, Slot, step

    battery = Battery(capacity_kwh=10.0, charge_kw=2.4, deliver_kw=2.4, eta_in=1.0, eta_out=1.0)
    slot = Slot(hours=0.25, buy=0.1, sell=0.05, load_kwh=0.1, solar_kwh=0.35)  # 1 kW surplus
    r = step(slot, battery, 2.0, Action.CHARGE)
    assert r.charged == pytest.approx(0.6)  # 2.4 kW in total
    assert r.grid_charged == pytest.approx(0.35)  # of which 1.4 kW from the grid
    assert r.grid_import == pytest.approx(0.35)


def test_deliver_without_energy_is_marked_empty() -> None:
    """The plan says deliver, but the battery is at min_SOC + buffer: the panel shows *Accu leeg*."""
    from dataclasses import replace

    today = datetime(2026, 11, 30, tzinfo=TZ)
    day = [0.40] * 24  # dear all day: nothing to charge for
    prices = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(today + timedelta(days=1), day)})
    now = today + timedelta(hours=22, minutes=7)
    markets = horizon_markets(prices, now, TZ)
    slots = build_horizon(
        markets,
        now,
        buy=lambda t, m: m + 0.12,
        sell=lambda t, m, d: m,
        load=lambda t, a: 0.1,
        solar=lambda t: 0.0,
        daylight=lambda t: False,
    )
    outcome = make_plan(slots, replace(BAT, soc=10.0, buffer=0.0), now, PlannerSettings())
    future = [q for q in plan_quarters(outcome, prices, now, TZ, **_fns()) if not q["past"] and "action" in q]
    delivering = [q for q in future if q["action"] == "deliver"]
    assert delivering and all(q.get("empty") for q in delivering)
    full = make_plan(slots, replace(BAT, soc=90.0, buffer=0.0), now, PlannerSettings())
    first = next(q for q in plan_quarters(full, prices, now, TZ, **_fns()) if not q["past"] and q.get("action") == "deliver")
    assert "empty" not in first
