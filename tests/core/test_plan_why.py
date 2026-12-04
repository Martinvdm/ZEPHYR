"""Why this plan: reasons per block and notes (OPDRACHT-waarom-dit-plan)."""

from __future__ import annotations

from datetime import datetime, timedelta

from test_forecast_plan import TZ, _horizon, _midnight, _raw

from zephyr_core.forecast_plan import BatteryInput, horizon_markets, make_plan, market_slots
from zephyr_core.plan_why import explain, room_days
from zephyr_core.planner import Action, PlannerSettings

SETTINGS = PlannerSettings(wear_cost=0.03)


def _plan(day: list[float], bat: BatteryInput, load: float = 0.2, solar: float = 0.0, settings: PlannerSettings = SETTINGS):  # type: ignore[no-untyped-def]
    today, tomorrow = _midnight(2026, 11, 26), _midnight(2026, 11, 27)
    slots = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(tomorrow, day)})
    now = today + timedelta(hours=1)
    outcome = make_plan(_horizon(horizon_markets(slots, now, TZ), now, load=load, solar=solar), bat, now, settings)
    explain(outcome, settings, TZ)
    return outcome


EMPTY = BatteryInput(capacity_kwh=11.04, soc=10.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)
NIGHT_EVENING = [0.05] * 6 + [0.15] * 11 + [0.40] * 4 + [0.15] * 3


def test_cheap_night_dear_evening_charge_grid_pays() -> None:
    outcome = _plan(NIGHT_EVENING, EMPTY)
    charge = next(b for b in outcome.blocks if b.action is Action.CHARGE)
    why = charge.why
    assert why is not None and why["code"] == "charge_grid"
    assert why["value_later"] - why["cost_in_battery"] >= SETTINGS.grid_charge_cost  # invariant
    assert why["gain"] > 0
    assert why["peak"]["price"] >= why["value_later"]
    assert why["later_from"] < why["later_to"]
    assert why["limit"] in ("full", "enough") and why["soc_end"] > EMPTY.soc
    deliver = next(b for b in outcome.blocks if b.action is Action.DELIVER and b.why)
    assert deliver.why is not None and deliver.why["code"] == "deliver"
    assert deliver.why["value_later"] > deliver.why["cost_in_battery"]
    # The old fields stay; why is an extra field.
    d = charge.as_dict()
    assert {"action", "start", "end", "kwh", "price", "indicative", "solar_kwh", "why"} <= set(d)
    codes = [n["code"] for n in outcome.why_notes]
    assert "day_saving" in codes and "no_grid_charge" not in codes
    saving = next(n for n in outcome.why_notes if n["code"] == "day_saving" and n["day"] == "2026-11-27")
    assert saving["cost"] < saving["cost_no_battery"]


def test_flat_day_no_grid_charge() -> None:
    outcome = _plan([0.20] * 24, EMPTY)
    assert not [b for b in outcome.blocks if b.action is Action.CHARGE]
    note = next(n for n in outcome.why_notes if n["code"] == "no_grid_charge")
    assert note["best_gain"] < 0


def test_solar_into_the_battery() -> None:
    from zephyr_core.forecast_plan import build_horizon

    today = _midnight(2026, 11, 26)
    day = [0.20] * 17 + [0.60] * 4 + [0.20] * 3
    slots = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(_midnight(2026, 11, 27), day)})
    now = today + timedelta(hours=1)
    horizon = build_horizon(
        horizon_markets(slots, now, TZ),
        now,
        buy=lambda t, m: m + 0.12,
        sell=lambda t, m, d: m,
        load=lambda t, ahead: 0.15,
        solar=lambda t: 0.4 if 9 <= t.astimezone(TZ).hour < 14 else 0.0,
        daylight=lambda t: 9 <= t.astimezone(TZ).hour < 14,
    )
    half = BatteryInput(capacity_kwh=11.04, soc=40.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)
    outcome = make_plan(horizon, half, now, SETTINGS)
    explain(outcome, SETTINGS, TZ)
    solar = next(b for b in outcome.blocks if b.why and b.why["code"] == "charge_solar")
    assert solar.why is not None and solar.why["soc_end"] > half.soc


def test_hold_before_the_peak() -> None:
    full = BatteryInput(capacity_kwh=11.04, soc=90.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)
    outcome = _plan([0.20] * 17 + [0.60] * 4 + [0.20] * 3, full)
    hold = next(b for b in outcome.blocks if b.action is Action.HOLD and b.why and b.why["code"] == "hold_for_later")
    assert hold.why is not None and hold.why["value_later"] > 0.5 and hold.why["peak"]["price"] >= 0.6


def test_empty_with_buffer_note() -> None:
    bat = BatteryInput(capacity_kwh=10.0, soc=60.0, min_soc=10.0, max_soc=90.0, charge_kw=2.4, deliver_kw=2.4, buffer=10.0)
    outcome = _plan([0.40] * 20 + [0.10] * 4, bat, load=0.3)
    note = next(n for n in outcome.why_notes if n["code"] == "buffer")
    assert note["buffer_pct"] == 10.0 and note["min_soc"] == 10.0 and note["from"]


def test_buffer_used_note() -> None:
    bat = BatteryInput(capacity_kwh=10.0, soc=40.0, min_soc=10.0, max_soc=90.0, charge_kw=2.4, deliver_kw=2.4, buffer=10.0)
    settings = PlannerSettings(wear_cost=0.03, buffer_release_hours=8)
    outcome = _plan([0.30] * 3 + [0.90] * 3 + [0.20] * 18, bat, load=0.4, settings=settings)
    note = next(n for n in outcome.why_notes if n["code"] == "buffer_used")
    assert note["kwh"] > 0 and note["refill_at"] is not None and note["refill_at"] > note["from"]
    assert not [n for n in outcome.why_notes if n["code"] == "buffer"]


def _sunny(sun_kwh: float):  # type: ignore[no-untyped-def]
    from zephyr_core.forecast_plan import build_horizon

    today = _midnight(2026, 11, 26)
    day = [0.05] * 6 + [0.35] * 3 + [0.10] * 8 + [0.60] * 4 + [0.25] * 3
    slots = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(_midnight(2026, 11, 27), day)})
    now = today + timedelta(hours=1)
    horizon = build_horizon(
        horizon_markets(slots, now, TZ),
        now,
        buy=lambda t, m: m + 0.12,
        sell=lambda t, m, d: m,
        load=lambda t, ahead: 0.15,
        solar=lambda t: sun_kwh if 9 <= t.astimezone(TZ).hour < 15 else 0.0,
        daylight=lambda t: 9 <= t.astimezone(TZ).hour < 15,
    )
    empty = BatteryInput(capacity_kwh=11.04, soc=10.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)
    outcome = make_plan(horizon, empty, now, SETTINGS)
    explain(outcome, SETTINGS, TZ)
    return outcome


def test_grid_charging_stops_early_for_the_sun() -> None:
    outcome = _sunny(0.5)  # 2 kW of sun over 6 h: the battery fills from the sun
    charge = next(b for b in outcome.blocks if b.action is Action.CHARGE)
    assert charge.why is not None and charge.why["limit"] == "solar"
    assert charge.why["solar_kwh_later"] > 1.0
    day = next(n for n in outcome.why_notes if n["code"] == "solar_day")
    assert day["to_battery_kwh"] > 1.0


def test_little_sun_goes_to_the_house() -> None:
    outcome = _sunny(0.03)  # 120 W: less than the house uses
    day = next(n for n in outcome.why_notes if n["code"] == "solar_day")
    assert day["kwh"] > 0 and day["to_battery_kwh"] == 0 and day["to_house_kwh"] == day["kwh"]


# --- OPDRACHT-waarom-ruimte-maken: tariffs of 2027 (no netting): buy = market + 0.15, sell = market ---

SPRING = [0.10] * 6 + [0.22] * 3 + [0.12] * 2 + [0.01] * 4 + [0.10] * 2 + [0.30] * 4 + [0.15] * 3
NEGATIVE = [0.10] * 6 + [0.22] * 3 + [0.12] * 4 + [-0.25] * 2 + [0.10] * 2 + [0.30] * 4 + [0.15] * 3


def _spring(day: list[float], solar_kw: float, allow_export: bool = False, soc: float = 90.0):  # type: ignore[no-untyped-def]
    from zephyr_core.forecast_plan import build_horizon

    today = _midnight(2027, 4, 15)
    slots = market_slots({"raw_today": _raw(today, day), "raw_tomorrow": _raw(_midnight(2027, 4, 16), day)})
    now = today + timedelta(hours=6)
    horizon = build_horizon(
        horizon_markets(slots, now, TZ),
        now,
        buy=lambda t, m: m + 0.15,
        sell=lambda t, m, d: m,
        load=lambda t, ahead: 0.12,
        solar=lambda t: solar_kw / 4 if 11 <= t.astimezone(TZ).hour < 15 else 0.0,
        daylight=lambda t: 7 <= t.astimezone(TZ).hour < 19,
    )
    bat = BatteryInput(capacity_kwh=11.0, soc=soc, min_soc=10.0, max_soc=100.0, charge_kw=2.4, deliver_kw=2.4)
    settings = PlannerSettings(wear_cost=0.02, allow_export=allow_export)
    outcome = make_plan(horizon, bat, now, settings)
    explain(outcome, settings, TZ)
    return outcome


def _codes(outcome) -> list[str]:  # type: ignore[no-untyped-def]
    return [(b.why or {}).get("code", "") for b in outcome.blocks]


def test_deliver_to_make_room_for_the_sun() -> None:
    """April, 90 % at 06:00, 2 kW of sun 11–15 h (±6 kWh surplus): the morning delivery makes room."""
    outcome = _spring(SPRING, 2.0)
    first = outcome.blocks[0]
    assert first.action is Action.DELIVER and first.why is not None
    why = first.why
    assert why["code"] == "deliver_room_solar"
    assert why["surplus_kwh"] > 0 and 0.1 <= why["room_kwh"] <= first.kwh
    full = datetime.fromisoformat(why["full_at"]).astimezone(TZ)
    assert 11 <= full.hour < 15 and full.date().isoformat() == "2027-04-15"
    assert why["sell_then"] < 0.05 and "cost_in_battery" in why  # the deliver fields stay
    note = next(n for n in outcome.why_notes if n["code"] == "make_room")
    assert note["reason"] == "solar" and note["by"] == why["full_at"] and note["kwh"] == why["room_kwh"]
    assert room_days(outcome, TZ)["2027-04-15"]["blocks"] >= 1


def test_export_to_make_room_for_the_sun() -> None:
    """With export on and a morning price above the midday price ÷ η: export_room_solar with a gain."""
    outcome = _spring(SPRING, 2.0, allow_export=True)
    export = next(b for b in outcome.blocks if b.action is Action.EXPORT)
    assert export.why is not None and export.why["code"] == "export_room_solar"
    assert export.why["gain"] > 0 and export.why["sell_now"] > export.why["sell_then"]


def test_deliver_to_make_room_for_negative_prices() -> None:
    """Negative buy price 13–15 h, battery full in the morning: deliver_room_negative."""
    outcome = _spring(NEGATIVE, 0.0, soc=95.0)
    first = outcome.blocks[0]
    assert first.why is not None and first.why["code"] == "deliver_room_negative"
    start = datetime.fromisoformat(first.why["neg_from"]).astimezone(TZ)
    end = datetime.fromisoformat(first.why["neg_to"]).astimezone(TZ)
    assert (start.hour, end.hour) == (13, 15) and first.why["buy_min"] < 0
    note = next(n for n in outcome.why_notes if n["code"] == "make_room")
    assert note["reason"] == "negative" and note["at"] == first.why["neg_from"]


def test_no_room_code_on_a_winter_day_or_a_tiny_surplus() -> None:
    outcome = _plan(NIGHT_EVENING, EMPTY)
    assert not [c for c in _codes(outcome) if "_room_" in c]
    assert not [n for n in outcome.why_notes if n["code"] == "make_room"]
    # Sun just above the house (0.12 kWh per quarter): 16 quarters × 0.003 = ±0.05 kWh surplus a day,
    # from a battery at 99 %: under 0.1 kWh that does not fit, so no room code.
    small = _spring(SPRING, (0.12 + 0.05 / 16) * 4, soc=99.0)
    assert not [c for c in _codes(small) if "_room_" in c]
