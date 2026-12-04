"""4-12: the ENTSO-e integration's sensor as the price source (only what its sensor shows)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zephyr.cost_recorder import market_price
from custom_components.zephyr.prices import price_state

ATTRS = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "prices" / "entsoe_average_sensor.json").read_text())
ENTITY = "sensor.entso_e_average_electricity_price"


async def test_entsoe_sensor_reads_as_quarters(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime.fromisoformat("2026-12-04T00:55:00+01:00"))
    hass.states.async_set(ENTITY, "0.476", ATTRS)
    state = price_state(hass, ENTITY)
    assert state is not None and len(state.attributes["raw_today"]) == 96 and state.attributes["raw_tomorrow"] == []
    moment = datetime.fromisoformat("2026-12-04T00:45:00+01:00")
    assert market_price(state, moment) == 0.25988  # the quarter, not an hour mean
    assert market_price(state, dt_util.as_utc(moment)) == 0.25988


async def test_entsoe_is_offered_as_a_readable_source(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    from unittest.mock import AsyncMock, patch

    from custom_components.zephyr.price_sources import async_sources

    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime.fromisoformat("2026-12-04T00:55:00+01:00"))
    other = MockConfigEntry(domain="entsoe")
    other.add_to_hass(hass)
    registry = er.async_get(hass)
    avg = registry.async_get_or_create(
        "sensor", "entsoe", "avg", config_entry=other, suggested_object_id="entso_e_average_electricity_price"
    )
    low = registry.async_get_or_create("sensor", "entsoe", "low", config_entry=other, suggested_object_id="entso_e_lowest_energy_price")
    hass.states.async_set(avg.entity_id, "0.476", ATTRS)
    hass.states.async_set(low.entity_id, "0.25", {"unit_of_measurement": "€/kWh"})
    entry = MockConfigEntry(domain="zephyr", options={})
    with patch("custom_components.zephyr.price_sources._reference", AsyncMock(return_value={})):
        out = await async_sources(hass, entry)  # type: ignore[arg-type]
    rows = [c for c in out["candidates"] if c.get("kind") == "entsoe"]
    assert len(rows) == 1 and rows[0]["entity"] == avg.entity_id and rows[0]["readable"] is True
    assert rows[0]["resolution_minutes"] == 15
