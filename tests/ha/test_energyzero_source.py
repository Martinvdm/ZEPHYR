"""Prices from HA's own EnergyZero integration (action ``energyzero.get_energy_prices``).

The answer's shape (periods with ``price``, ``start``, ``end``) and the fields of the action come
from HA's documentation and the action page in a running HA, not from its code.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics
from custom_components.zephyr.prices import price_state, raw_from_energyzero

from .conftest import FakeSets
from .test_planner import _setup, _test_day, _tick  # noqa: F401 (_test_day: autouse)


def test_the_answer_is_read_wherever_the_list_sits() -> None:
    period = {"price": 0.18, "start": "2026-11-30T00:00:00+01:00", "end": "2026-11-30T00:15:00+01:00", "timestamp": "x"}
    assert raw_from_energyzero({"prices": [period]})[0]["value"] == 0.18
    assert raw_from_energyzero({"electricity": {"prices": [period]}})[0]["start"] == period["start"]
    assert raw_from_energyzero({"prices": [{"price": None}]}) == []


async def test_prices_from_energyzero(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    energyzero = MockConfigEntry(domain="energyzero", data={})
    energyzero.add_to_hass(hass)
    sensor = (
        er.async_get(hass)
        .async_get_or_create(
            "sensor", "energyzero", "x_current_market_price", config_entry=energyzero, suggested_object_id="energyzero_current_market_price"
        )
        .entity_id
    )
    hass.states.async_set(sensor, "0.2176", {"unit_of_measurement": "€/kWh"})  # the sensor includes VAT
    calls: list[dict[str, Any]] = []

    async def get_prices(call: ServiceCall) -> dict[str, Any]:
        calls.append(dict(call.data))
        start = datetime.strptime(call.data["start"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt_util.get_default_time_zone())
        if start.date() > dt_util.now().date():
            raise ValueError("No prices for tomorrow yet")
        return {
            "prices": [
                {
                    "price": 0.1 + 0.001 * q,
                    "start": (start + timedelta(minutes=15 * q)).isoformat(),
                    "end": (start + timedelta(minutes=15 * (q + 1))).isoformat(),
                }
                for q in range(96)
            ]
        }

    hass.services.async_register("energyzero", "get_energy_prices", get_prices, supports_response=SupportsResponse.ONLY)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=sensor)
    assert calls[0]["incl_vat"] is False and calls[0]["price_type"] == "market" and calls[0]["interval"] == "quarter"
    assert calls[0]["config_entry"] == energyzero.entry_id
    state = price_state(hass, sensor)
    assert state is not None and len(state.attributes["raw_today"]) == 96
    assert state.attributes["raw_today"][36]["value"] == 0.136  # 09:00, bare
    await _tick(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_plan_state").state == "active"
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["prices"]["action_source"] == "energyzero" and diag["prices"]["core_nordpool"] is False
