"""Per-set shadow data over a reload and a restart (OPDRACHT-M7b-overname-historie §2)."""

from __future__ import annotations

import time
from datetime import timedelta
from typing import Any
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .conftest import FakeSets
from .test_shadow import _install_with_p1


def _fill(entry: Any) -> None:
    coordinator = next(iter(entry.runtime_data.coordinators.values()))
    now_iso = dt_util.utcnow().isoformat(timespec="seconds")
    coordinator.history.clear()
    coordinator.history.extend([[now_iso, 60.0, -470, 0, 1, 0, 470, -470] for _ in range(5)])
    coordinator.events.append([time.monotonic() - 100, "limit", {"output": [0, 470]}])
    coordinator.health.episodes.append([time.monotonic() - 3000, time.monotonic() - 2900])
    control = entry.runtime_data.control
    control.grid_history.rows.extend([[now_iso, 5, -20, 40] for _ in range(3)])
    control.engine.distributor.counts["added"] = 4


async def test_history_survives_a_reload_and_a_restart(hass: HomeAssistant, fake_sets: FakeSets, hass_storage: dict[str, Any]) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    _fill(entry)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = next(iter(entry.runtime_data.coordinators.values()))
    assert len(coordinator.history) >= 5 and coordinator.history[0][-1] == -470
    assert [e[1] for e in coordinator.events][:1] == ["limit"]
    assert len(coordinator.health.episodes) == 1
    assert len(entry.runtime_data.control.grid_history.rows) >= 3

    # A restart: the saved data comes back; a row older than 24 h is dropped.
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    key = f"zephyr.{entry.entry_id}.shadow_data"
    stored = hass_storage[key]["data"]
    first = next(iter(stored["sets"].values()))
    old = (dt_util.utcnow() - timedelta(hours=25)).isoformat(timespec="seconds")
    first["history"].insert(0, [old, 50.0, 0, 0, 1, 0, 0, 0])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = next(iter(entry.runtime_data.coordinators.values()))
    times = [r[0] for r in coordinator.history]
    assert old not in times and sum(1 for r in coordinator.history if r[-1] == -470) == 5
    assert entry.runtime_data.control.engine.distributor.counts["added"] >= 4


async def test_a_restart_without_unload_still_saves(hass: HomeAssistant, fake_sets: FakeSets, hass_storage: dict[str, Any]) -> None:
    """An update restarts HA without unloading the entry: the pending save is written when HA stops."""
    from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE

    entry = await _install_with_p1(hass, fake_sets)
    key = f"zephyr.{entry.entry_id}.shadow_data"
    hass_storage.pop(key, None)
    _fill(entry)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_FINAL_WRITE)
    await hass.async_block_till_done()
    stored = hass_storage[key]["data"]
    first = next(iter(stored["sets"].values()))
    assert sum(1 for r in first["history"] if r[-1] == -470) == 5
    assert len(stored["grid"]["rows"]) >= 3


async def test_twin_days_survive_a_restart_and_setup_does_not_wait(
    hass: HomeAssistant, fake_sets: FakeSets, hass_storage: dict[str, Any]
) -> None:
    """OPDRACHT-tweeling-drift-dagtotalen §B/§C: the twin's days come back; the restore runs as a task."""
    entry = await _install_with_p1(hass, fake_sets)
    engine = entry.runtime_data.control.engine
    assert engine.twin_export() is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    key = f"zephyr.{entry.entry_id}.shadow_data"
    stored = hass_storage[key]["data"]
    today = stored["twin"]["today"]["day"]
    stored["twin"]["today"]["charged_wh_zephyr"] = 5000.0
    stored["twin"]["days"] = [{"day": "2000-01-01", "complete": True}]
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    summary = entry.runtime_data.control.engine.twin_summary()
    assert summary is not None and summary["days"][0]["day"] == "2000-01-01"
    current = summary["days"][-1]
    assert current["day"] == today and current["restarted"] is True and current["charged_wh_zephyr"] >= 5000.0


async def test_a_busy_start_up_does_not_replace_the_saved_history(
    hass: HomeAssistant, fake_sets: FakeSets, hass_storage: dict[str, Any]
) -> None:
    """OPDRACHT-restart-rewrite-en-historie §2.2: at a busy start of HA the read waits for a free
    slot. The save armed meanwhile was what the read got back (HA's Store hands a pending write to
    ``async_load``): the history lasted only since the last restart. Now nothing is armed or saved
    before the file is read; the temperature days come back too."""
    import asyncio

    from homeassistant.helpers.storage import Store

    entry = await _install_with_p1(hass, fake_sets)
    _fill(entry)
    coordinator = next(iter(entry.runtime_data.coordinators.values()))
    coordinator.temp_days["2026-12-05"] = [41.0, 30.0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    key = f"zephyr.{entry.entry_id}.shadow_data"
    assert hass_storage[key]["data"]["sets"]

    gate = asyncio.Event()
    original = Store.async_load

    async def slow_load(store: Store[Any]) -> Any:
        if store.key == key:
            await gate.wait()  # other integrations are still loading
        return await original(store)

    with patch.object(Store, "async_load", slow_load):
        assert await hass.config_entries.async_setup(entry.entry_id)
        for _ in range(20):  # let the start-up run on; the read keeps waiting
            await asyncio.sleep(0)
        shadow = entry.runtime_data.shadow_store
        assert shadow is not None and not shadow.restored
        assert shadow._store._data is None  # nothing pending that the read would get back
        await shadow.async_save()  # an interval save before the read: skipped
        assert hass_storage[key]["data"]["sets"]
        gate.set()
        await hass.async_block_till_done()
    coordinator = next(iter(entry.runtime_data.coordinators.values()))
    assert sum(1 for r in coordinator.history if r[-1] == -470) == 5
    assert coordinator.temp_days["2026-12-05"] == [41.0, 30.0]
    assert shadow.restored and shadow.status["rows"] == {"1": 5}
