"""An all-in price sensor as source (OPDRACHT-prijsbron-all-in-dubbel).

A supplier's own sensor (Tibber …) is no source: it cannot be chosen, and one set before is
replaced by the market price with a notice. A Nord Pool sensor with VAT and markup in it can be
marked all-in (``price_all_in``): ZEPHYR turns it back into the market price, so the import
price it shows is the sensor's price, not taxed twice.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.cost_recorder import market_price
from custom_components.zephyr.price_sources import ISSUE_SUPPLIER, async_replace_supplier
from custom_components.zephyr.prices import price_state

from .conftest import FakeSets
from .test_costs import P1, _setup
from .test_price_sources import BARE, _reference, _register

TIBBER = "sensor.tibber_electricity_price"
ALL_IN = "sensor.nordpool_kwh_nl_eur_all_in"


def _tibber(hass: HomeAssistant) -> None:
    er.async_get(hass).async_get_or_create("sensor", "tibber", "price", suggested_object_id="tibber_electricity_price")
    hass.states.async_set(TIBBER, "0.5232", {"unit_of_measurement": "EUR/kWh"})


async def test_a_supplier_sensor_cannot_be_chosen(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    entry = await _setup(hass, fake_sets, freezer)
    _tibber(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"price_entity": TIBBER}})
    msg = await client.receive_json()
    assert msg["result"] == {"ok": False, "errors": {"price_entity": "supplier_all_in"}}
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, "price_entity": TIBBER})
    assert result["errors"] == {"price_entity": "supplier_all_in"}
    assert hass.config_entries.async_get_entry(entry.entry_id).options["price_entity"] != TIBBER


async def test_a_supplier_sensor_set_before_is_replaced_with_a_notice(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    _tibber(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": TIBBER})
    await hass.async_block_till_done()
    # The all-in state never reaches the planner or the costs as a market price.
    assert price_state(hass, TIBBER) is None
    _register(hass, BARE, 1.0)
    _reference(aioclient_mock)
    new = await async_replace_supplier(hass, hass.config_entries.async_get_entry(entry.entry_id))
    await hass.async_block_till_done()
    assert new == BARE
    assert hass.config_entries.async_get_entry(entry.entry_id).options["price_entity"] == BARE
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SUPPLIER)
    assert issue is not None and issue.translation_placeholders == {"entity": TIBBER, "new": BARE}
    # After the reload the notice stays (the panel shows it) until a source is chosen.
    assert await async_replace_supplier(hass, hass.config_entries.async_get_entry(entry.entry_id)) is None
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SUPPLIER) is not None


async def test_a_supplier_sensor_without_a_market_source_gives_the_issue_only(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    hass.states.async_remove("sensor.nordpool_test")
    _tibber(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": TIBBER})
    await hass.async_block_till_done()
    _reference(aioclient_mock)
    assert await async_replace_supplier(hass, hass.config_entries.async_get_entry(entry.entry_id)) is None
    assert hass.config_entries.async_get_entry(entry.entry_id).options["price_entity"] == TIBBER
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SUPPLIER)
    assert issue is not None and issue.translation_key == "price_source_supplier_none"
    assert entry.runtime_data.planner is None or not entry.runtime_data.planner.inputs.get("price_slots")


@pytest.mark.parametrize("supplier", ["own", "tibber"])
async def test_an_all_in_sensor_gives_its_own_price_as_import_price(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, supplier: str
) -> None:
    """The case of the report: the all-in sensor shows € 0,5232, ZEPHYR's *Nu* must too (not € 0,76)."""
    entry = await _setup(hass, fake_sets, freezer, tariff_supplier=supplier)
    start = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0)
    raw = [{"start": start + timedelta(hours=h), "end": start + timedelta(hours=h + 1), "value": 0.5232} for h in range(24)]
    er.async_get(hass).async_get_or_create("sensor", "nordpool", ALL_IN, suggested_object_id=ALL_IN.split(".", 1)[1])
    hass.states.async_set(ALL_IN, "0.5232", {"raw_today": raw, "raw_tomorrow": [], "unit": "kWh", "currency": "EUR"})
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": ALL_IN, "price_all_in": True})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    tariffs = entry.runtime_data.tariffs.tariffs_for(dt_util.now().date())
    state = price_state(hass, ALL_IN)
    assert state is not None and state.attributes["all_in_sensor"] == "0.5232"
    market = market_price(state, dt_util.now())
    assert market is not None and market < 0.5232 / 1.21  # taxes and margin are out
    assert tariffs.buy(market) == pytest.approx(0.5232, abs=0.005)
    assert tariffs.buy(float(state.state)) == pytest.approx(0.5232, abs=0.005)
    # Without the option the same sensor is taxed twice (the report: about € 0,76).
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_all_in": False})
    await hass.async_block_till_done()
    twice = market_price(price_state(hass, ALL_IN), dt_util.now())
    assert twice == pytest.approx(0.5232) and tariffs.buy(twice) > 0.7
