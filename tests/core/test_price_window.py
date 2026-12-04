"""Price slots (Nord Pool) and zero-meter control without a price window (1-12, 0.8.152)."""

from __future__ import annotations

from sim.runner import Simulation, constant
from zephyr_core.engine import ReasonCode
from zephyr_core.price_window import parse_nordpool_raw


def test_parse_accepts_iso_strings_and_skips_junk() -> None:
    raw = [{"start": "2026-11-25T00:00:00+01:00", "end": "2026-11-25T01:00:00+01:00", "value": 0.1}, {"start": None}, "x"]
    slots = parse_nordpool_raw(raw)
    assert len(slots) == 1 and slots[0].price == 0.1


def test_zero_meter_delivers_what_the_house_needs_whatever_the_price() -> None:
    """A cheap hour, SOC 50 %, house 400 W: the battery delivers ≈ 400 W (before: 0 W, not_expensive)."""
    sim = Simulation(load=constant(400.0), solar=constant(0.0))
    sim.sets[0].soc = 50.0
    trace = sim.run(120)
    assert abs(trace.battery[-1] + 400) < 40
    assert sim.engine.last_reason is ReasonCode.DELIVERING


def test_zero_meter_never_charges_from_the_grid_below_the_old_reserve() -> None:
    """SOC 15 % (under the old reserve of 20 %), no sun: no grid charging (before: reserve_charge)."""
    sim = Simulation(load=constant(300.0), solar=constant(0.0))
    sim.sets[0].soc = 15.0
    trace = sim.run(300)
    assert max(trace.battery) <= 0
    assert sim.engine.last_reason is not ReasonCode.RESERVE_CHARGE


def test_entsoe_time_price_list_becomes_quarters() -> None:
    """The ENTSO-e integration's ``prices`` (4-12): {time, price} per quarter, €/kWh."""
    import json
    from datetime import timedelta
    from pathlib import Path

    from zephyr_core.price_window import parse_time_price

    path = Path(__file__).resolve().parents[1] / "fixtures" / "prices" / "entsoe_average_sensor.json"
    attrs = json.loads(path.read_text())
    slots = parse_time_price(attrs["prices"])
    assert len(slots) == 96
    assert all(s.end - s.start == timedelta(minutes=15) for s in slots)  # the last one too
    assert slots[0].start.isoformat() == "2026-12-04T00:00:00+01:00" and slots[0].price == 0.31703
    assert parse_time_price([{"time": "bad", "price": 1}, {"price": 2}, None]) == []
