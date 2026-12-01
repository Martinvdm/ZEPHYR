"""Maximum power of a set changed by another system (OPDRACHT-setgrenzen-melding)."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.core.zensdk import NEVER_WRITE

from .conftest import FakeSets
from .test_shadow import _install_with_p1

HOST = "10.0.0.10"


def _coordinator(entry: Any) -> Any:
    return next(iter(entry.runtime_data.coordinators.values()))


def _max_events(coordinator: Any) -> list[dict[str, Any]]:
    return [details for _, kind, details in coordinator.events if kind == "max_limit"]


async def _read(hass: HomeAssistant, fake_sets: FakeSets, entry: Any, **props: int) -> None:
    answer = fake_sets.answers[HOST]
    assert isinstance(answer, dict)
    answer["properties"].update(props)
    await _coordinator(entry).async_refresh()
    await hass.async_block_till_done()


async def test_a_changed_maximum_is_an_event_and_asks_a_new_plan(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    coordinator = _coordinator(entry)
    assert _max_events(coordinator) == []  # the first read is no change
    planner = MagicMock()
    entry.runtime_data.planner = planner
    await _read(hass, fake_sets, entry, chargeMaxLimit=800)
    assert _max_events(coordinator) == [{"charge": [2400, 800]}]
    assert coordinator.limit_changed_at is not None
    assert coordinator.limit_previous == {"charge": 2400}
    planner.async_request.assert_called()
    lines = [line for line in entry.runtime_data.control.log if line.get("event") == "max_limit"]
    assert lines and lines[-1]["charge"] == [2400, 800] and lines[-1]["set"] == coordinator.number
    limits = coordinator.power_limits()
    assert limits["charge"]["reported"] == 800 and limits["charge"]["model"] is not None
    entry.runtime_data.planner = None


async def test_a_maximum_of_zero_is_a_repair_until_it_is_back(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    issue_id = _coordinator(entry).max_zero_issue_id
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, issue_id) is None  # a lower maximum is no repair
    await _read(hass, fake_sets, entry, chargeMaxLimit=0)
    assert registry.async_get_issue(DOMAIN, issue_id) is not None
    await _read(hass, fake_sets, entry, chargeMaxLimit=800)
    assert registry.async_get_issue(DOMAIN, issue_id) is None


async def test_a_change_during_a_restart_is_seen(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _read(hass, fake_sets, entry, chargeMaxLimit=800)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    answer = fake_sets.answers[HOST]
    assert isinstance(answer, dict)
    answer["properties"]["chargeMaxLimit"] = 1000
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert {"charge": [800, 1000]} in _max_events(_coordinator(entry))


async def test_zephyr_never_writes_the_maximum(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    assert {"chargeMaxLimit", "inverseMaxPower"} <= NEVER_WRITE
    await _install_with_p1(hass, fake_sets)
    assert not [props for _, props in fake_sets.writes if {"chargeMaxLimit", "inverseMaxPower"} & set(props)]


async def test_a_changed_maximum_is_an_event_in_diagnose(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: Any) -> None:
    """OPDRACHT-setgrens-gebeurtenis-diagnose: `zephyr/events` lists it, newest first, with wall time; also after a restart."""
    from datetime import datetime

    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)

    async def events() -> list[dict[str, Any]]:
        await client.send_json_auto_id({"type": "zephyr/events"})
        return list((await client.receive_json())["result"]["events"])

    assert not [e for e in await events() if e["kind"] == "max_limit"]  # the first read is no change
    await _read(hass, fake_sets, entry, chargeMaxLimit=800)
    found = [e for e in await events() if e["kind"] == "max_limit"]
    assert len(found) == 1
    event = found[0]
    assert (event["set"], event["charge"], event["deliver"]) == (1, [2400, 800], None)
    when = datetime.fromisoformat(event["time"])
    assert abs(when.timestamp() - datetime.now().timestamp()) < 120
    times = [datetime.fromisoformat(e["time"]).timestamp() for e in await events() if e.get("time")]
    assert times == sorted(times, reverse=True)

    # After a restart the event comes back from the shadow store with its own time.
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    again = [e for e in await events() if e["kind"] == "max_limit"]
    assert len(again) == 1 and abs(datetime.fromisoformat(again[0]["time"]).timestamp() - when.timestamp()) <= 2
