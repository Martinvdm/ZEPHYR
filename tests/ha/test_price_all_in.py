"""An all-in price sensor as source (OPDRACHT-prijsbron-all-in-dubbel).

A supplier's own sensor (Tibber …) is a valid source: now from the sensor, ahead from Tibber's
own prices or EnergyZero, never taxed again. A Nord Pool sensor with VAT and markup in it can be
marked all-in (``price_all_in``): ZEPHYR turns it back into the market price, so the import
price it shows is the sensor's price, not taxed twice.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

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
from custom_components.zephyr.price_sources import ISSUE_SUPPLIER
from custom_components.zephyr.prices import price_state

from .conftest import FakeSets
from .test_costs import _setup
from .test_price_sources import _reference

TIBBER = "sensor.tibber_electricity_price"
ALL_IN = "sensor.nordpool_kwh_nl_eur_all_in"


def _tibber(hass: HomeAssistant) -> None:
    er.async_get(hass).async_get_or_create("sensor", "tibber", "price", suggested_object_id="tibber_electricity_price")
    hass.states.async_set(TIBBER, "0.5232", {"unit_of_measurement": "EUR/kWh"})


def _tibber_action(hass: HomeAssistant, price: float = 0.5232, homes: tuple[str, ...] = ("Home",)) -> list[dict[str, Any]]:
    """``tibber.get_prices`` as the Tibber integration answers: per home, per quarter, all-in."""
    from homeassistant.core import ServiceCall, SupportsResponse

    calls: list[dict[str, Any]] = []
    start = dt_util.now().replace(hour=0, minute=0, second=0, microsecond=0)

    async def get_prices(call: ServiceCall) -> dict[str, Any]:
        calls.append(dict(call.data))
        rows = [{"start_time": (start + timedelta(minutes=15 * q)).isoformat(sep=" "), "price": price} for q in range(96)]
        return {"prices": {home: [dict(r, price=round(price + 0.1 * i, 4)) for r in rows] for i, home in enumerate(homes)}}

    hass.services.async_register("tibber", "get_prices", get_prices, supports_response=SupportsResponse.ONLY)
    return calls


async def _use_tibber(hass: HomeAssistant, entry: Any, **options: Any) -> Any:
    _tibber(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": TIBBER, **options})
    await hass.async_block_till_done()
    return hass.config_entries.async_get_entry(entry.entry_id)


async def test_a_supplier_sensor_can_be_chosen(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: WebSocketGenerator
) -> None:
    client = await hass_ws_client(hass)
    entry = await _setup(hass, fake_sets, freezer)
    _tibber(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"price_entity": TIBBER}})
    msg = await client.receive_json()
    assert msg["result"]["ok"] is True
    await hass.async_block_till_done()
    assert hass.config_entries.async_get_entry(entry.entry_id).options["price_entity"] == TIBBER


async def test_tibber_now_from_the_sensor_ahead_from_tibber(
    hass: HomeAssistant,
    fake_sets: FakeSets,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """The report: HA shows € 0,5232 from Tibber; ZEPHYR's *Nu* must too, with prices ahead."""
    client = await hass_ws_client(hass)
    entry = await _setup(hass, fake_sets, freezer)
    _reference(aioclient_mock)
    calls = _tibber_action(hass, homes=("Other", "Home"))
    ir.async_create_issue(hass, DOMAIN, ISSUE_SUPPLIER, is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key=ISSUE_SUPPLIER)
    entry = await _use_tibber(hass, entry)
    # The issue of #422 is gone at the start; no new one.
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SUPPLIER) is None
    assert calls, "Tibber's own prices were asked"
    runtime = entry.runtime_data
    # No supplier at Tariffs: the sensor's supplier counts.
    assert runtime.tariffs.supplier == "tibber" and runtime.tariffs.from_sensor
    tariffs = runtime.tariffs.tariffs_for(dt_util.now().date())
    state = price_state(hass, TIBBER)
    assert state is not None and state.attributes["ahead"] == "tibber"
    market = market_price(state, dt_util.now())
    assert market is not None and tariffs.buy(market) == pytest.approx(0.5232, abs=0.005)
    # Prices ahead for the planner: the rest of the day, Tibber's own (the matching home).
    later = dt_util.now() + timedelta(hours=3)
    assert tariffs.buy(market_price(state, later)) == pytest.approx(0.5232, abs=0.005)
    assert len(state.attributes["raw_today"]) == 96
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    msg = await client.receive_json()
    status = next(f for g in msg["result"]["groups"] for f in g["fields"] if f["key"] == "price_entity")["status"]
    assert status["state"] == "ok" and status["source"] == "supplier" and status["ahead"] == "tibber"
    assert status["price_slots"] == 49  # the current quarter (11:45) up to midnight
    assert msg["result"]["supplier_from_sensor"] == "tibber"
    # The check: sensor beside EnergyZero + table, per day in the diagnostics.
    runtime.supplier_ahead.observe(dt_util.utcnow(), 0.5232)
    check = runtime.supplier_ahead.diagnostics()["supplier_check"]
    assert check[dt_util.now().date().isoformat()]["n"] == 1


async def test_another_supplier_gets_its_prices_ahead_from_energyzero(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, aioclient_mock: AiohttpClientMocker
) -> None:
    """Without Tibber's action (or another supplier): EnergyZero + the supplier's tariff table."""
    entry = await _setup(hass, fake_sets, freezer, tariff_supplier="zonneplan")
    _reference(aioclient_mock)
    entry = await _use_tibber(hass, entry)
    runtime = entry.runtime_data
    assert runtime.tariffs.supplier == "zonneplan" and not runtime.tariffs.from_sensor  # a choice stays
    state = price_state(hass, TIBBER)
    assert state is not None and state.attributes["ahead"] == "energyzero"
    assert len(state.attributes["raw_today"]) == 24  # EnergyZero per hour
    tariffs = runtime.tariffs.tariffs_for(dt_util.now().date())
    assert tariffs.buy(market_price(state, dt_util.now())) == pytest.approx(0.5232, abs=0.005)  # now: the sensor
    assert market_price(state, dt_util.now() + timedelta(hours=3)) == pytest.approx(0.08 + 0.002 * 14, abs=1e-6)
    assert runtime.supplier_ahead.diagnostics()["ahead"] == "energyzero"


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
