"""OPDRACHT-offgrid-paneel-data: the off-grid socket in zephyr/sets and zephyr/sets/offgrid."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.zephyr.const import DOMAIN

from .conftest import FakeSets
from .test_live import _switch
from .test_shadow import _install_with_p1, _p1

HOST = "10.0.0.10"


async def _sets(client: Any) -> list[dict[str, Any]]:
    await client.send_json_auto_id({"type": "zephyr/sets"})
    return (await client.receive_json())["result"]["sets"]


async def _report(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, seconds: float, **props: Any) -> None:
    answer = fake_sets.answers[HOST]
    assert isinstance(answer, dict)
    answer["properties"].update(props)
    answer["timestamp"] = int(answer.get("timestamp", 1795000000)) + int(seconds)
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_set_without_a_socket_has_no_offgrid(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: Any) -> None:
    await _install_with_p1(hass, fake_sets)
    answer = fake_sets.answers[HOST]
    assert isinstance(answer, dict)
    client = await hass_ws_client(hass)
    assert (await _sets(client))[0]["offgrid"]["mode"] == "off"  # the fixture reports gridOffMode 2
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    coordinator = next(iter(entry.runtime_data.coordinators.values()))
    answer["properties"].pop("gridOffMode")
    await coordinator.async_refresh()
    assert (await _sets(client))[0]["offgrid"] is None
    await client.send_json_auto_id({"type": "zephyr/sets/offgrid", "set_id": coordinator_key(entry), "mode": "on"})
    reply = await client.receive_json()
    assert reply["success"] is False and reply["error"]["code"] == "not_supported"


def coordinator_key(entry: Any) -> str:
    return next(iter(entry.runtime_data.coordinators))


async def test_shadow_mode_writes_nothing(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: Any) -> None:
    await _install_with_p1(hass, fake_sets)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/sets/offgrid", "set_id": coordinator_key(entry), "mode": "on"})
    reply = await client.receive_json()
    assert reply["success"] is False and reply["error"]["code"] == "shadow"
    assert fake_sets.writes == []
    assert (await _sets(client))[0]["offgrid"]["shadow"] is True


async def test_switching_the_socket_writes_only_gridoffmode_and_checks(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    key = coordinator_key(entry)
    client = await hass_ws_client(hass)
    before = len(fake_sets.writes)
    await client.send_json_auto_id({"type": "zephyr/sets/offgrid", "set_id": key, "mode": "on"})
    assert (await client.receive_json())["success"] is True
    socket_writes = [w for _, w in fake_sets.writes[before:] if "gridOffMode" in w]
    assert socket_writes == [{"gridOffMode": 0}]
    assert (await _sets(client))[0]["offgrid"]["pending"] == "on"
    await _report(hass, fake_sets, freezer, 16, gridOffMode=0)
    # One more poll: whether the first one falls within 16 s depends on where the clock starts
    # within the poll interval (failed now and then in CI).
    await _report(hass, fake_sets, freezer, 15)
    client = await hass_ws_client(hass)
    view = (await _sets(client))[0]["offgrid"]
    assert view["mode"] == "on" and view["pending"] is None and view["failed_at"] is None

    # The set does not take "off": one more write after 15 s, then failed_at and no pending.
    before = len(fake_sets.writes)
    await client.send_json_auto_id({"type": "zephyr/sets/offgrid", "set_id": key, "mode": "off"})
    assert (await client.receive_json())["success"] is True
    await _report(hass, fake_sets, freezer, 16, gridOffMode=0)
    await _report(hass, fake_sets, freezer, 16, gridOffMode=0)
    assert [w for _, w in fake_sets.writes[before:] if "gridOffMode" in w] == [{"gridOffMode": 2}, {"gridOffMode": 2}]
    client = await hass_ws_client(hass)
    view = (await _sets(client))[0]["offgrid"]
    assert view["pending"] is None and view["failed_at"] is not None and view["mode"] == "on"
    # The set reports another mode itself (the app): failed_at goes.
    await _report(hass, fake_sets, freezer, 5, gridOffMode=2)
    client = await hass_ws_client(hass)
    assert (await _sets(client))[0]["offgrid"]["failed_at"] is None


async def test_not_an_admin_is_refused(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: Any, hass_read_only_access_token: str
) -> None:
    await _install_with_p1(hass, fake_sets)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": "zephyr/sets/offgrid", "set_id": coordinator_key(entry), "mode": "on"})
    reply = await client.receive_json()
    assert reply["success"] is False and reply["error"]["code"] == "unauthorized"
