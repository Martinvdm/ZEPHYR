"""Price sources found in HA and checked against EnergyZero (IDEE-prijsbron-automatisch)."""

from __future__ import annotations

from datetime import UTC, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.price_sources import ISSUE_NOT_BARE, async_check

from .conftest import FakeSets
from .test_costs import EZ_URL, _ez, _setup

BARE = "sensor.nordpool_kwh_nl_eur_3_10_0"
WITH_VAT = "sensor.nordpool_kwh_nl_eur_3_10_021"


def _register(hass: HomeAssistant, entity: str, factor: float) -> None:
    registry = er.async_get(hass)
    registry.async_get_or_create("sensor", "nordpool", entity, suggested_object_id=entity.split(".", 1)[1])
    start = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0)
    raw = [
        {
            "start": start + timedelta(minutes=15 * q),
            "end": start + timedelta(minutes=15 * (q + 1)),
            "value": round((0.08 + 0.002 * (q // 4)) * factor, 5),
        }
        for q in range(96)
    ]
    hass.states.async_set(entity, "0.1", {"raw_today": raw, "raw_tomorrow": [], "unit": "kWh", "currency": "EUR"})


def _reference(aioclient_mock: AiohttpClientMocker) -> None:
    start = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0)
    hours = {(start + timedelta(hours=h)).astimezone(UTC): round(0.08 + 0.002 * h, 5) for h in range(24)}
    aioclient_mock.get(EZ_URL, json=_ez(hours))


async def test_sources_are_found_checked_and_one_is_recommended(
    hass: HomeAssistant,
    fake_sets: FakeSets,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    hass_ws_client: WebSocketGenerator,
) -> None:
    client = await hass_ws_client(hass)
    await _setup(hass, fake_sets, freezer)
    _register(hass, BARE, 1.0)
    _register(hass, WITH_VAT, 1.21)
    er.async_get(hass).async_get_or_create("sensor", "tibber", "price", suggested_object_id="tibber_price")
    _reference(aioclient_mock)
    await client.send_json_auto_id({"type": "zephyr/price_sources"})
    msg = await client.receive_json()
    assert msg["success"] is True
    found: dict[str, Any] = msg["result"]
    by_entity = {c["entity"]: c for c in found["candidates"]}
    assert by_entity[BARE]["status"] == "bare" and by_entity[BARE]["resolution_minutes"] == 15
    assert by_entity[WITH_VAT]["status"] == "vat"
    assert by_entity["sensor.tibber_price"]["reason"] == "supplier_all_in" and not by_entity["sensor.tibber_price"]["readable"]
    assert found["recommended"] == BARE


async def test_a_price_sensor_with_vat_gets_a_repair_issue(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    _register(hass, BARE, 1.0)
    _register(hass, WITH_VAT, 1.21)
    _reference(aioclient_mock)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": WITH_VAT})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    await async_check(hass, entry)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_NOT_BARE)
    assert issue is not None
    assert issue.translation_placeholders == {"entity": WITH_VAT, "reason": "vat", "suggestion": BARE}
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": BARE})
    await hass.async_block_till_done()
    await async_check(hass, hass.config_entries.async_get_entry(entry.entry_id))
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_NOT_BARE) is None



async def test_a_price_sensor_marked_all_in_gets_no_repair_issue(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    _register(hass, BARE, 1.0)
    _register(hass, WITH_VAT, 1.21)
    _reference(aioclient_mock)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": WITH_VAT})
    await hass.async_block_till_done()
    await async_check(hass, hass.config_entries.async_get_entry(entry.entry_id))
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_NOT_BARE) is not None
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_all_in": True})
    await hass.async_block_till_done()
    await async_check(hass, hass.config_entries.async_get_entry(entry.entry_id))
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_NOT_BARE) is None

async def test_energyzero_is_read_through_its_action(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, aioclient_mock: AiohttpClientMocker
) -> None:
    from homeassistant.core import ServiceCall, SupportsResponse
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.zephyr.price_sources import async_sources

    entry = await _setup(hass, fake_sets, freezer)
    ez = MockConfigEntry(domain="energyzero", data={})
    ez.add_to_hass(hass)
    registry = er.async_get(hass)
    for key in ("current_market_price", "current_all_in_price", "average_market_price"):
        registry.async_get_or_create("sensor", "energyzero", key, config_entry=ez, suggested_object_id=f"energyzero_{key}")
    start = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0)

    async def get_prices(call: ServiceCall) -> dict[str, Any]:
        assert call.data["incl_vat"] is False
        return {
            "prices": [
                {
                    "price": round(0.08 + 0.002 * (q // 4), 5),
                    "start": (start + timedelta(minutes=15 * q)).isoformat(),
                    "end": (start + timedelta(minutes=15 * (q + 1))).isoformat(),
                }
                for q in range(96)
            ]
        }

    hass.services.async_register("energyzero", "get_energy_prices", get_prices, supports_response=SupportsResponse.ONLY)
    _reference(aioclient_mock)
    found = await async_sources(hass, entry)
    ours = [c for c in found["candidates"] if c.get("kind") == "energyzero"]
    assert len(ours) == 1 and ours[0]["entity"] == "sensor.energyzero_current_market_price"
    assert ours[0]["readable"] is True and ours[0]["status"] == "bare" and ours[0]["resolution_minutes"] == 15
    assert found["recommended"] == "sensor.energyzero_current_market_price"
