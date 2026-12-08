"""OPDRACHT-sensoren-pack-cycli: sensors per battery pack and cycles per set."""

from __future__ import annotations

import copy
import json
from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_shadow import _install_with_p1

HOST = "10.0.0.10"


async def _wait(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: int) -> None:
    for _ in range(max(1, seconds // 5)):
        freezer.tick(timedelta(seconds=5))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


async def test_a_sensor_per_pack(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    await _wait(hass, freezer, 10)
    registry = er.async_get(hass)
    first = hass.states.get("sensor.zephyr_set_1_pack_1_soc")
    assert first is not None and float(first.state) == 53 and first.attributes["unit_of_measurement"] == "%"
    assert first.attributes["state_class"] == "measurement" and first.attributes["serial_end"] == "…0001"
    assert float(hass.states.get("sensor.zephyr_set_1_pack_4_soc").state) == 54
    temp = hass.states.get("sensor.zephyr_set_1_pack_1_temperature")
    assert temp is not None and temp.attributes["unit_of_measurement"] == "°C" and float(temp.state) > 0
    # OPDRACHT-sensor-omvormertemperatuur: the inverter (hyperTmp, 0.1 K) next to the warmest pack.
    inverter = hass.states.get("sensor.zephyr_set_1_inverter_temperature")
    assert inverter is not None and inverter.attributes["unit_of_measurement"] == "°C"
    hyper = fake_sets.answers[HOST]["properties"]["hyperTmp"]
    assert float(inverter.state) == pytest.approx((hyper - 2731) / 10, abs=0.05)
    assert registry.async_get("sensor.zephyr_set_1_inverter_temperature").disabled_by is None
    del fake_sets.answers[HOST]["properties"]["hyperTmp"]
    await _wait(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_set_1_inverter_temperature").state in ("unknown", "unavailable")
    fake_sets.answers[HOST]["properties"]["hyperTmp"] = hyper
    entry = registry.async_get("sensor.zephyr_set_1_pack_1_soc")
    assert entry is not None and entry.unique_id == "JO2AEXAMPLE0001_soc"
    for kind in ("cell_min", "cell_max", "cell_delta"):  # diagnostic, off by default
        cell = registry.async_get(f"sensor.zephyr_set_1_pack_1_{kind}")
        assert cell is not None and cell.disabled_by is not None and cell.entity_category == "diagnostic"

    # The order of packData turned around: each entity keeps its own pack.
    data = fake_sets.answers[HOST]
    assert isinstance(data, dict)
    data["packData"] = list(reversed(data["packData"]))
    data["packData"][0]["socLevel"] = 60  # the pack ending in 0004
    await _wait(hass, freezer, 10)
    assert float(hass.states.get("sensor.zephyr_set_1_pack_1_soc").state) == 53
    assert float(hass.states.get("sensor.zephyr_set_1_pack_4_soc").state) == 60

    # A pack gone: unavailable, not removed. A new pack: new entities.
    gone = data["packData"].pop(0)
    new = copy.deepcopy(gone)
    new["sn"] = "GO2AEXAMPLE0005"
    data["packData"].append(new)
    await _wait(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_set_1_pack_4_soc").state == "unavailable"
    added = [e for e in er.async_entries_for_config_entry(registry, entry.config_entry_id) if e.unique_id == "GO2AEXAMPLE0005_soc"]
    assert len(added) == 1 and float(hass.states.get(added[0].entity_id).state) == 60


async def test_cycles_per_set_and_in_total(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _wait(hass, freezer, 900)
    state = hass.states.get("sensor.zephyr_set_1_cycles")
    assert state is not None and state.attributes["state_class"] == "total"
    attrs = state.attributes
    assert attrs["delivered_kwh"] > 0.1 and attrs["offset"] == 0
    assert float(state.state) == pytest.approx(attrs["delivered_kwh"] / attrs["usable_kwh"], abs=0.01)
    total = hass.states.get("sensor.zephyr_cycles")
    assert total is not None and float(total.state) == pytest.approx(float(state.state), abs=0.01)

    # Cycles before ZEPHYR, added to the own count; shown in zephyr/sets.
    key = next(iter(entry.runtime_data.coordinators))
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "cycles_before": 10}]})
    msg = await client.receive_json()
    assert msg["success"] is True and msg["result"]["reload"] is False
    await _wait(hass, freezer, 60)
    state = hass.states.get("sensor.zephyr_set_1_cycles")
    assert state.attributes["offset"] == 10
    assert float(state.state) == pytest.approx(10 + state.attributes["delivered_kwh"] / state.attributes["usable_kwh"], abs=0.01)
    await client.send_json_auto_id({"type": "zephyr/sets"})
    listed = (await client.receive_json())["result"]["sets"][0]
    assert listed["cycles_before"] == 10
    assert listed["cycles"] == pytest.approx(float(state.state), abs=0.05)
    diag = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
    assert "EXAMPLE0001" not in diag
