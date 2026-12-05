"""OPDRACHT-meting-klein-vermogen: the measurement with one button, and the passive count."""

from __future__ import annotations

import time

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.core.engine import Mode
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_shadow import P1, _install_with_p1

FAST = ((-150, 0.2), (-100, 0.2), (-75, 0.2), (-50, 0.2), (-30, 0.2), (100, 0.2), (50, 0.2))


async def _install(hass: HomeAssistant, fake_sets: FakeSets):  # type: ignore[no-untyped-def]
    entry = await _install_with_p1(hass, fake_sets)
    hass.states.async_set(P1, "301", {"device_class": "power", "unit_of_measurement": "W"})
    await hass.async_block_till_done()
    return entry


def _fast(control) -> None:  # type: ignore[no-untyped-def]
    sp = control.small_power
    sp.steps, sp.pause_s, sp.tick_s = FAST, 0.05, 0.05


async def test_one_series_one_flash_write_and_the_mode_back(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _install(hass, fake_sets)
    control = entry.runtime_data.control
    _fast(control)
    mode_before = control.engine.mode
    assert mode_before is not Mode.STANDBY
    fake_sets.writes.clear()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/measure_small_power/start"})
    msg = await client.receive_json()
    assert msg["success"] and msg["result"]["ok"] is True and msg["result"]["refused"] == []
    assert control.engine.mode is Mode.STANDBY  # during the run
    await hass.async_block_till_done(wait_background_tasks=True)
    writes = [p for _, p in fake_sets.writes]
    flash = [w for w in writes if w.get("smartMode") == 0]
    assert flash == [{"inputLimit": 0, "outputLimit": 0, "smartMode": 0}]  # one standby, at the end
    assert writes[0] == {"acMode": 2, "outputLimit": 150, "inputLimit": 0, "smartMode": 1}
    modes = [w["acMode"] for w in writes if "acMode" in w]
    assert modes == [2, 1]  # one change of direction, from delivering to charging
    # F.3: 0 W in RAM only at the change of direction, not between steps in the same direction.
    zero = {"inputLimit": 0, "outputLimit": 0, "smartMode": 1}
    pause = [i for i, w in enumerate(writes) if w == zero]
    charge_first = next(i for i, w in enumerate(writes) if w.get("acMode") == 1)
    assert pause and all(i < charge_first for i in pause[:1]) and len([i for i in pause if i < charge_first]) == 1
    assert control.engine.mode is mode_before
    run = control.small_power.runs[-1]
    assert run["status"] == "done" and len(run["steps"]) == 7
    assert [s["power"] for s in run["steps"]] == [p for p, _ in FAST]
    assert set(run["proposal"]) == {"deliver", "charge"}
    counters = control.engine.counters(time.monotonic())
    assert next(iter(counters.values()))["flash_by_cause"]["test"] == 1
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["small_power"]["runs"][-1]["status"] == "done"
    assert "small_power_passive" in diag["sets"][0]
    await client.send_json_auto_id({"type": "zephyr/small_power"})
    view = (await client.receive_json())["result"]
    assert view["runs"][-1]["status"] == "done" and view["passive"][0]["set"] == 1 and view["running"] is None


async def test_refused_with_reasons(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install(hass, fake_sets)
    control = entry.runtime_data.control
    control.shadow = False
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(DOMAIN, "measure_small_power", {}, blocking=True)
    assert err.value.translation_key == "small_power_live"
    control.shadow = True
    key = next(iter(entry.runtime_data.coordinators))
    control.foreign_in_shadow[key] = time.monotonic() - 60
    assert [r["code"] for r in control.small_power.blocked()] == ["foreign"]
    assert await control.small_power.async_start() == [{"code": "foreign"}]
    assert control.small_power.running is None
    # With the change itself: what changed, how long ago and how long to wait.
    from custom_components.zephyr.core.small_power import ForeignChange

    control.foreign_changes.append(ForeignChange(time.monotonic() - 60, "Set 1", "output", 800, 0))
    detail = control.small_power.blocked()[0]
    assert detail["limit"] == "output" and (detail["from_w"], detail["to_w"]) == (800, 0)
    assert 55 <= detail["age_s"] <= 65 and 235 <= detail["wait_s"] <= 245 and detail["count_15m"] == 1


async def test_another_controller_aborts_and_keeps_the_steps(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install(hass, fake_sets)
    control = entry.runtime_data.control
    sp = control.small_power
    sp.steps = ((-150, 0.3), (-100, 0.3), (-75, 3.0), (-50, 0.3))
    sp.pause_s, sp.tick_s = 0.05, 0.05
    mode_before = control.engine.mode
    assert await sp.async_start() == []
    key = next(iter(entry.runtime_data.coordinators))
    while sp.running is not None and sp.running.get("step", 0) < 3:
        await hass.async_block_till_done()
        await __import__("asyncio").sleep(0.05)
    control.foreign_in_shadow[key] = time.monotonic()
    await hass.async_block_till_done(wait_background_tasks=True)
    run = sp.runs[-1]
    assert run["status"] == "aborted" and run["reason"] == "foreign"
    assert [s["power"] for s in run["steps"]] == [-150, -100, -75]  # 1–2 done, 3 broken off
    assert run["proposal"] is None and set(run["partial"]) == {"deliver", "charge"}  # F.2
    writes = [p for _, p in fake_sets.writes]
    assert writes[-1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 0}
    assert control.engine.mode is mode_before


async def test_a_restart_in_the_middle(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install(hass, fake_sets)
    control = entry.runtime_data.control
    sp = control.small_power
    mode_before = control.engine.mode
    sp.steps, sp.pause_s, sp.tick_s = ((-150, 30.0),), 0.05, 0.05
    assert await sp.async_start() == []
    await hass.async_block_till_done()
    # Home Assistant stops in the middle: the store still says "running".
    task = sp._task
    assert task is not None
    stored = await sp._store.async_load()
    assert stored is not None and stored["running"]["mode_before"] == mode_before.value
    sp._store.async_load = lambda: _async(stored)  # type: ignore[method-assign]
    task.cancel()
    sp.runs.clear()
    sp._after_restart(dict(stored["running"]))
    assert sp.runs[-1]["status"] == "aborted" and sp.runs[-1]["reason"] == "restart"
    assert control.engine.mode is mode_before


async def _async(value):  # type: ignore[no-untyped-def]
    return value


async def test_the_passive_count_is_kept(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install(hass, fake_sets)
    sp = entry.runtime_data.control.small_power
    key = next(iter(entry.runtime_data.coordinators))
    from custom_components.zephyr.core.small_power import PassiveBands

    bands = PassiveBands()
    for t in range(0, 180, 2):
        bands.update(float(t), "2026-12-04", 1, 33, 0, 0.0, None)
    sp.passive[key] = bands
    await sp._save()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    again = entry.runtime_data.control.small_power
    assert again.passive_view(key)["charge 30-60"]["count"] == 1


async def test_a_lasting_jump_in_the_house_load_aborts_and_is_recorded(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    """F.1: one odd P1 reading is no jump; two in a row are, and the run keeps what it saw."""
    import asyncio

    entry = await _install(hass, fake_sets)
    control = entry.runtime_data.control
    sp = control.small_power
    sp.steps, sp.pause_s, sp.tick_s = ((-150, 8.0),), 0.05, 0.05
    sp._settle_s = lambda: 0.2  # type: ignore[method-assign]
    assert await sp.async_start() == []

    async def p1(watts: int) -> None:
        hass.states.async_set(P1, str(watts), {"device_class": "power", "unit_of_measurement": "W"})
        await hass.async_block_till_done()
        await asyncio.sleep(0.3)

    for watts in (300, 302, 304, 650, 306, 308):  # one odd reading
        await p1(watts)
    assert sp.running is not None
    for watts in (700, 705, 710):
        await p1(watts)
    await hass.async_block_till_done(wait_background_tasks=True)
    run = sp.runs[-1]
    assert run["status"] == "aborted" and run["reason"] == "load_jump"
    jump = run["steps"][-1]["jump"]
    assert jump["house_w"] - jump["house_before_w"] > 200
