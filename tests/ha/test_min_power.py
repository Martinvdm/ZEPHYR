"""Smallest power per model, settable, with a floor (MEET-W9 §7.1, §7.3)."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from .conftest import FakeSets
from .test_shadow import _install_with_p1


async def _fields(client) -> dict:  # type: ignore[no-untyped-def]
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    view = (await client.receive_json())["result"]
    return {f["key"]: f for g in view["groups"] for f in g["fields"]}


async def test_model_standard_user_value_and_floor(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    control = entry.runtime_data.control
    assert control is not None
    for coordinator in entry.runtime_data.coordinators.values():
        coordinator.product = "SolarFlow 2400 AC+"
    control.refresh_min_power()
    s = control.engine.settings
    assert (s.min_power, s.min_for(1), s.min_power_restart_margin) == (50, 100, 50)
    assert control.min_power_view()["source"]["min_power_deliver"] == "model"

    client = await hass_ws_client(hass)
    fields = await _fields(client)
    assert fields["min_power_deliver"]["auto_value"] == 50 and fields["min_power_deliver"]["model_floor"] == 30
    assert fields["min_power_charge"]["auto_value"] == 100 and fields["min_power_charge"]["model_floor"] == 50

    # Below the floor: refused.
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"min_power_deliver": 20}})
    result = (await client.receive_json())["result"]
    assert result["ok"] is False and result["errors"]["min_power_deliver"] == "below_model_floor"

    # 75 W: live, source user.
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"min_power_deliver": 75}})
    assert (await client.receive_json())["result"]["ok"] is True
    await hass.async_block_till_done()
    assert entry.runtime_data.control is control
    assert control.engine.settings.min_power == 75
    assert control.min_power_view()["source"]["min_power_deliver"] == "user"

    # The number entity: 0 = automatic again.
    await hass.services.async_call("number", "set_value", {"entity_id": "number.zephyr_min_power_deliver", "value": 10}, blocking=True)
    await hass.async_block_till_done()
    assert entry.options["min_power_deliver"] == 30  # raised to the floor
    await hass.services.async_call("number", "set_value", {"entity_id": "number.zephyr_min_power_deliver", "value": 0}, blocking=True)
    await hass.async_block_till_done()
    assert "min_power_deliver" not in entry.options
    assert control.engine.settings.min_power == 50


async def test_unknown_model_keeps_100_w(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    control = entry.runtime_data.control
    assert control is not None
    for coordinator in entry.runtime_data.coordinators.values():
        coordinator.product = "Unknown thing"
    control.refresh_min_power()
    assert control.engine.settings.min_power == 100
    assert control.min_power_view()["model"]["source"] == "default"
