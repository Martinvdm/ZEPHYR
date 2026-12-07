"""Live control (M4b): switch, writer, write test, stop."""

from __future__ import annotations

import time
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_shadow import _install_with_p1, _p1


async def _switch(hass: HomeAssistant, on: bool) -> None:
    await hass.services.async_call("switch", "turn_on" if on else "turn_off", {"entity_id": "switch.zephyr_control"}, blocking=True)
    await hass.async_block_till_done()


async def test_switch_is_off_by_default(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    for _ in range(4):
        await _p1(hass, freezer, 300)
    assert hass.states.get("switch.zephyr_control").state == "off"
    assert fake_sets.writes == []


async def test_live_takes_over_and_writes(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    assert hass.states.get("switch.zephyr_control").state == "on"
    assert hass.states.get("sensor.zephyr_control").state == "active"
    for _ in range(4):
        await _p1(hass, freezer, 300)
    power = [p for _, p in fake_sets.writes if "outputLimit" in p and p.get("smartMode") == 1]
    assert power, fake_sets.writes
    # Taken over from 760 W, never a step to 0 W; with +300 W import it delivers more.
    assert all(p["outputLimit"] >= 760 for p in power)
    assert max(p["outputLimit"] for p in power) > 760


async def test_leaving_live_sends_zero_once(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    await _switch(hass, False)
    assert fake_sets.writes[-1][1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 1}
    count = len(fake_sets.writes)
    for _ in range(5):
        await _p1(hass, freezer, 400)
    assert len(fake_sets.writes) == count  # shadow again: nothing more


async def test_counters_keep_live_writes_after_switching_off(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    # Seen 25-11 (0.5.4): 33 live writes, but the counter said 5 after switching back to shadow.
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(4):
        await _p1(hass, freezer, 300)
    await _switch(hass, False)
    ram_written = sum(1 for _, p in fake_sets.writes if p.get("smartMode") == 1)
    assert ram_written >= 2  # at least one command while live and the 0 W when leaving
    diag = await async_get_config_entry_diagnostics(hass, entry)
    counts = next(iter(diag["control"]["counters"].values()))
    assert counts["ram_24h"] >= ram_written


async def test_live_refused_without_p1(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    for watts in (300, 310, 305, 300):
        await _p1(hass, freezer, watts)
    for _ in range(12):  # then P1 silent
        freezer.tick(timedelta(seconds=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError):
        await _switch(hass, True)
    assert hass.states.get("switch.zephyr_control").state == "off"


async def test_stop_while_live_keeps_the_last_command(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """HA stops without a restart: no 0 W either (nobody shuts HA down; at a power cut there is no time)."""
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    count = len(fake_sets.writes)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    assert len(fake_sets.writes) == count


def _power_writes(fake_sets: FakeSets, start: int) -> list[dict[str, int]]:
    """Power and acMode commands (the fake set keeps reporting other SOC limits: those it gets anyway)."""
    return [p for _, p in fake_sets.writes[start:] if {"outputLimit", "inputLimit", "acMode"} & set(p)]


async def test_reload_while_live_hands_over(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """A reload leaves the sets at their command: no 0 W, no acMode, live at once (handover.py)."""
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    old = entry.runtime_data.control
    setpoint = old.engine.controller.setpoint
    count = len(fake_sets.writes)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    assert control is not old and control.handed_over
    assert not control.shadow and hass.states.get("switch.zephyr_control").state == "on"
    assert control.engine.controller.setpoint == setpoint
    assert _power_writes(fake_sets, count) == []  # nothing at the reload itself
    for _ in range(3):
        await _p1(hass, freezer, 300)
    writes = _power_writes(fake_sets, count)
    assert all(w.get("outputLimit", 1) != 0 and "acMode" not in w for w in writes), writes
    assert [e["event"] for e in control.live_history][-1] == "handover"
    freezer.tick(timedelta(seconds=200))  # the hand-over timer was cancelled: no late 0 W
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert not any(w == {"inputLimit": 0, "outputLimit": 0, "smartMode": 1} for w in _power_writes(fake_sets, count))


async def test_unload_without_new_setup_goes_to_zero(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Nobody takes the control over within 120 s (a failed setup): the sets go to 0 W then."""
    from custom_components.zephyr.handover import HANDOVER_FOR

    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    count = len(fake_sets.writes)
    freezer.tick(timedelta(seconds=HANDOVER_FOR + 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _power_writes(fake_sets, count) == [{"inputLimit": 0, "outputLimit": 0, "smartMode": 1}]


async def test_disable_while_live_sends_zero(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    from homeassistant.config_entries import ConfigEntryDisabler

    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    assert await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert fake_sets.writes[-1][1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 1}


async def test_remove_while_live_sends_zero(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert fake_sets.writes[-1][1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 1}


async def test_write_test_only_in_standby(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "test_command", {"power": -300, "duration": 5}, blocking=True)
    await hass.services.async_call("select", "select_option", {"entity_id": "select.zephyr_mode", "option": "standby"}, blocking=True)
    await hass.services.async_call(DOMAIN, "test_command", {"power": -300, "duration": 1}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    writes = [p for _, p in fake_sets.writes]
    assert writes[0] == {"acMode": 2, "outputLimit": 300, "inputLimit": 0, "smartMode": 1}
    assert writes[-1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 0}  # back in standby (flash)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["live"]["test"]["power"] == -300
    assert diag["control"]["live"]["writes"]["1"]["ok_24h"] == 2
    # MEET-W9: per report the AC flows, DC, P1 and time; a summary per test (last 10).
    report = diag["control"]["live"]["test"]["reports"][0]
    assert {"t", "ts", "home", "grid_in", "dc", "soc", "p1", "smartMode", "acMode"} <= set(report)
    summary = diag["control"]["live"]["tests"][-1]
    assert summary["power"] == -300 and "efficiency" in summary and "within_10w_s" in summary
    assert "idle_small_24h" in diag["control"]


PRICE = "sensor.nordpool_test"


async def _set_prices(hass: HomeAssistant, expensive_now: bool) -> None:
    from homeassistant.util import dt as dt_util

    now = dt_util.now().replace(minute=0, second=0, microsecond=0)
    start = now.replace(hour=0)
    raw = []
    for h in range(24):
        t = start + timedelta(hours=h)
        price = 0.10
        if (t == now) == expensive_now and t.hour in ((now.hour,) if expensive_now else ((now.hour + 3) % 24,)):
            price = 0.50
        raw.append({"start": t, "end": t + timedelta(hours=1), "value": price})
    hass.states.async_set(PRICE, "0.1", {"raw_today": raw, "raw_tomorrow": []})


async def _options(hass: HomeAssistant, entry, **extra: object) -> None:  # type: ignore[no-untyped-def]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": "sensor.p1_meter_power", **extra})
    await hass.async_block_till_done()


async def test_zero_meter_delivers_also_in_a_cheap_hour(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """0.8.152 (1-12): zero-meter control delivers what the battery has, whatever the prices;
    a price sensor no longer blocks delivering (before: not_expensive)."""
    from homeassistant.util import dt as dt_util

    freezer.move_to(dt_util.now().replace(hour=12, minute=10, second=0, microsecond=0))
    entry = await _install_with_p1(hass, fake_sets)
    await _set_prices(hass, expensive_now=False)
    await _options(hass, entry, price_entity=PRICE)
    for _ in range(15):
        await _p1(hass, freezer, 300)
    assert float(hass.states.get("sensor.zephyr_setpoint").state) < 0
    assert hass.states.get("sensor.zephyr_reason").state == "delivering"
    assert hass.states.get("binary_sensor.zephyr_expensive_hour") is None
    diag = await async_get_config_entry_diagnostics(hass, hass.config_entries.async_entries(DOMAIN)[0])
    assert "decision" not in diag["control"]["price"]


async def _slow_start(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, seconds: int) -> None:
    """The set keeps reporting its old limits (0 W, smartMode 0) while the house asks 750 W."""
    answer = fake_sets.answers["10.0.0.10"]
    for _ in range(seconds):
        answer["timestamp"] += 1
        await _p1(hass, freezer, 750)


async def test_slow_start_is_not_a_second_controller(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # Seen 26-11 (0.6.2): from standby the set showed outputLimit 0 / smartMode 0 for more than 6 s
    # after ZEPHYR wrote 730 W (relay start 9-17 s); ZEPHYR took that for a second controller
    # and went back to shadow mode three times in a row.
    await _install_with_p1(hass, fake_sets, "standby")
    for _ in range(3):
        await _p1(hass, freezer, 750)
    await _switch(hass, True)
    await _slow_start(hass, fake_sets, freezer, 15)
    assert hass.states.get("switch.zephyr_control").state == "on"
    sent = [p for _, p in fake_sets.writes if p.get("outputLimit")]
    assert sent, fake_sets.writes
    # Now the set has started: it reports the command.
    answer = fake_sets.answers["10.0.0.10"]
    answer["properties"].update({"outputLimit": sent[-1]["outputLimit"], "smartMode": 1, "outputHomePower": sent[-1]["outputLimit"]})
    for _ in range(10):
        answer["timestamp"] += 1
        await _p1(hass, freezer, 10)
    assert hass.states.get("switch.zephyr_control").state == "on"
    diag = await async_get_config_entry_diagnostics(hass, hass.config_entries.async_entries(DOMAIN)[0])
    assert next(iter(diag["control"]["live"]["writes"].values()))["smartmode_reverted_24h"] == 0


async def test_set_that_never_applies_counts_as_second_controller(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    await _install_with_p1(hass, fake_sets, "standby")
    for _ in range(3):
        await _p1(hass, freezer, 750)
    await _switch(hass, True)
    await _slow_start(hass, fake_sets, freezer, 45)
    assert hass.states.get("switch.zephyr_control").state == "off"


async def test_second_controller_stops_live(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 20)
    assert fake_sets.writes, "ZEPHYR should have written its take-over command"
    # Another system writes 1500 W; the reports show it, twice, after ZEPHYR's command settled.
    for i in range(2):
        fake_sets.answers["10.0.0.10"]["properties"].update({"outputLimit": 1500, "inputLimit": 0})
        fake_sets.answers["10.0.0.10"]["timestamp"] = 1795500000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    await hass.async_block_till_done()
    assert hass.states.get("switch.zephyr_control").state == "off"
    # Once 0 W before letting go: the set must not stay at ZEPHYR's last power.
    assert fake_sets.writes[-1][1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 1}
    from homeassistant.helpers import issue_registry as ir

    assert ir.async_get(hass).async_get_issue(DOMAIN, "second_controller") is not None
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    last = control.last_shadow
    assert last is not None and last["reason"] == "second_controller" and last["reports"]
    assert last["reports"][-1]["reported"] == [0, 1500] and not control.wanted_live
    foreign = [e for e in control.log if e.get("event") == "foreign_report"]
    assert len(foreign) == 2 and foreign[-1]["reported"] == [0, 1500] and "recent" in foreign[-1]


async def test_calibrating_set_is_left_alone(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # The set calibrates itself (socStatus 1) and sets its own limits: no second controller, and
    # ZEPHYR writes nothing to it (SPEC-basis §8), also not after the 5 minutes to standby.
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 20)
    count = len(fake_sets.writes)
    answer = fake_sets.answers["10.0.0.10"]
    answer["properties"].update({"socStatus": 1, "outputLimit": 1500, "inputLimit": 0})
    for i in range(40):
        answer["timestamp"] = 1795500000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    assert hass.states.get("switch.zephyr_control").state == "on"
    assert fake_sets.writes[count:] == []


async def test_the_sets_own_calibration_is_kept(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPDRACHT-kalibratie-duur-vastleggen: the period in the diagnosis, the store and the panel."""
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    answer = fake_sets.answers["10.0.0.10"]
    for i, status in enumerate([1] * 30 + [0] * 3):
        answer["properties"]["socStatus"] = status
        answer["timestamp"] = 1795500000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    [item] = diag["sets"]
    [period] = item["calibration_periods"]
    assert period["ended"] == "done" and period["duration_min"] >= 5
    assert item["calibration"] is None
    control = entry.runtime_data.control
    key = next(iter(entry.runtime_data.coordinators))
    assert control.set_calibration_watch.stats(key)["count"] == 1
    events = [r.get("event") for r in control.log_file.log]
    assert "set_calibration_start" in events and "set_calibration_end" in events
    await control._save_writes()
    stored = await control._writes_store.async_load()
    assert stored["_set_calibration"]["periods"][key][0]["ended"] == "done"


async def test_restart_while_live_keeps_the_last_command(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPDRACHT-tellers-relais-flash: a restart of HA writes no 0 W (no relay switch, no grid draw)."""
    from homeassistant.const import RESTART_EXIT_CODE

    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    count = len(fake_sets.writes)
    hass.exit_code = RESTART_EXIT_CODE
    try:
        hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
        await hass.async_block_till_done()
    finally:
        hass.exit_code = 0
    assert len(fake_sets.writes) == count


async def test_live_counters_match_the_writes_and_survive_a_reload(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    shadow = next(iter(diag["control"]["counters"].values()))  # what ZEPHYR would have sent
    await _switch(hass, True)
    for watts in (300, 500, 200, 400):
        await _p1(hass, freezer, watts)
    await hass.async_block_till_done(wait_background_tasks=True)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    counts = next(iter(diag["control"]["counters"].values()))
    writes = next(iter(diag["control"]["live"]["writes"].values()))
    live = counts["ram_24h"] + counts["flash_24h"] - shadow["ram_24h"] - shadow["flash_24h"]
    assert live == writes["ok_24h"] > 0
    assert counts["days"] and counts["days"][-1]["ram"] == counts["ram_24h"]
    decisions = diag["control"]["decisions"]
    assert all(d["commands"] for d in decisions if d.get("sent"))
    assert diag["control"]["p1_profile"]["timestamps"] == "last_reported"
    assert any(d.get("sent") for d in decisions)

    before = counts["ram_24h"]
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert next(iter(diag["control"]["counters"].values()))["ram_24h"] >= before


async def test_calibration_raises_the_limit_and_rests_at_full(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """SPEC-planner §3.5: limit to 100 % while due (cause calibration), no delivering while resting."""
    entry = await _install_with_p1(hass, fake_sets)
    control = entry.runtime_data.control
    user_max = control.engine.settings.max_soc
    control.set_calibration(True, False)
    assert control.engine.settings.max_soc == 100.0 and control.engine.limits_cause == "calibration"
    for _ in range(20):  # import: zero-meter delivers
        await _p1(hass, freezer, 800)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["last"]["setpoint"] < 0, diag["control"]["last"]
    control.set_calibration(True, True)  # full: rest while the set calibrates
    for _ in range(20):
        await _p1(hass, freezer, 800)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["last"]["setpoint"] >= 0  # nothing delivered while resting
    control.set_calibration(False, False)
    assert control.engine.settings.max_soc == user_max and not control.calibration_rest


def test_report_equal_to_an_earlier_own_command_is_not_foreign() -> None:
    # 28-11: ZEPHYR sent A, then B a few seconds later; the set, slow, still showed A.
    from custom_components.zephyr.control import _matches_earlier

    recent = [(100.0, 0, 800), (105.0, 0, 1200)]
    assert _matches_earlier(0, 810, recent, 115.0, 30.0)
    assert not _matches_earlier(0, 810, recent, 140.0, 30.0)  # too long ago: foreign after all
    assert not _matches_earlier(0, 1500, recent, 115.0, 30.0)  # never sent by ZEPHYR


async def test_p1_hiccup_holds_and_is_counted(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPDRACHT-p1-profiel §7.1/§8: P1 briefly unavailable while delivering: no command, counted."""
    from .test_shadow import P1

    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(4):
        await _p1(hass, freezer, 20)
    count = len(fake_sets.writes)
    for _ in range(2):  # two hiccups shortly after each other, as 15:53:57 and 15:53:59
        freezer.tick(timedelta(seconds=1))
        hass.states.async_set(P1, "unavailable")
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    assert _power_writes(fake_sets, count) == []
    diag = await async_get_config_entry_diagnostics(hass, entry)
    profile = diag["control"]["p1_profile"]
    assert profile["invalid_24h"] == 2 and profile["invalid_longest_24h_s"] == 1.0 and not profile["invalid_now"]


async def test_reload_reason_is_logged(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _p1(hass, freezer, 300)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "price_entity": "sensor.other_price"})
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    assert control.handed_over and not control.shadow
    assert control.live_history[-1] == control.live_history[-1] | {"event": "handover", "changed": ["price_entity"]}
    assert any(e.get("event") == "handover" and e.get("changed") == ["price_entity"] for e in control.log)


async def test_decisions_show_report_age_and_follow_reports_after_a_command(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """Diagnosis 28-11: the reported power lagged after a command; the log now shows it."""
    entry = await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    control = entry.runtime_data.control
    last = [d for d in control.log if "reason" in d][-1]
    assert {"ac", "report_age_s", "content_age_s"} <= set(last)
    assert last["ac"] == [0, 760]
    # A command, then the set's report changes while nothing else does: an extra line.
    control._watch_reports_until = float("inf")
    answer = fake_sets.answers["10.0.0.10"]
    assert isinstance(answer, dict)
    answer["properties"]["outputHomePower"] = 700
    answer["timestamp"] += 5
    freezer.tick(timedelta(seconds=6))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await _p1(hass, freezer, 300)
    assert any(d.get("ac") == [0, 700] for d in control.log)


async def test_own_use_measurement_standby_against_awake(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: WebSocketGenerator
) -> None:
    """SPEC-meerdere-sets V16: one button in shadow mode; standby and awake at 0 W, each a phase."""
    from custom_components.zephyr import control as control_module

    entry = await _install_with_p1(hass, fake_sets, "standby")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/self_use/start", "minutes": 15})
    reply = (await client.receive_json())["result"]
    assert reply["ok"] is False and reply["blocked"] == "mode" and reply["shadow"] is True
    await hass.services.async_call("select", "select_option", {"entity_id": "select.zephyr_mode", "option": "standby"}, blocking=True)

    control = entry.runtime_data.control
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    counter = entry.runtime_data.energy.counters.counter(serial)
    use = {"standby": 8.0, "awake": 21.0}  # W from the battery per phase
    real_sleep = control_module._sleep

    async def fake_sleep(seconds: float) -> None:
        measurement = control.self_use
        if measurement is not None and measurement.phase_start:
            counter.kwh["dc_discharged"] += use[measurement.phase] * seconds / 3_600_000
        freezer.tick(timedelta(seconds=seconds))
        await real_sleep(0)

    fake_sets.writes.clear()
    with patch.object(control_module, "_sleep", fake_sleep):
        await client.send_json_auto_id({"type": "zephyr/self_use/start", "minutes": 15})
        reply = (await client.receive_json())["result"]
        assert reply["ok"] and reply["running"]["phase"] == "standby"
        await hass.async_block_till_done(wait_background_tasks=True)
    view = control.self_use_view()  # (the websocket token has expired after two phases on the clock)
    assert view["running"] is None and view["last"]["complete"] is True
    result = next(iter(view["last"]["sets"].values()))
    assert result["standby_w"] == pytest.approx(8.0, abs=0.2) and result["awake_w"] == pytest.approx(21.0, abs=0.2)
    assert result["extra_awake_w"] == pytest.approx(13.0, abs=0.3)
    writes = [p for _, p in fake_sets.writes]
    assert {"inputLimit": 0, "outputLimit": 0, "smartMode": 1} in writes  # awake at 0 W in RAM
    assert writes[-1] == {"inputLimit": 0, "outputLimit": 0, "smartMode": 0}  # back in standby
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["self_use"]["last"]["complete"] is True


async def test_own_use_measurement_stops_when_going_live(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: WebSocketGenerator
) -> None:
    from custom_components.zephyr import control as control_module

    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    await hass.services.async_call("select", "select_option", {"entity_id": "select.zephyr_mode", "option": "standby"}, blocking=True)
    control = entry.runtime_data.control
    real_sleep = control_module._sleep
    calls = 0

    async def fake_sleep(seconds: float) -> None:
        nonlocal calls
        calls += 1
        if calls == 5:
            control.shadow = False  # the user turns live control on
        freezer.tick(timedelta(seconds=seconds))
        await real_sleep(0)

    with patch.object(control_module, "_sleep", fake_sleep):
        await client.send_json_auto_id({"type": "zephyr/self_use/start"})
        assert (await client.receive_json())["result"]["ok"]
        await hass.async_block_till_done(wait_background_tasks=True)
    control.shadow = True
    view = control.self_use_view()
    assert view["running"] is None and view["last"]["stopped"] == "live" and view["last"]["complete"] is False


async def _add_second_set(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    fake_sets.add("10.0.0.11", "standby", serial="EEB4AEXAMPLE002")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.11"})
    assert result["reason"] == "set_added"
    await hass.async_block_till_done()


async def test_live_with_two_sets(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """M7c: live with more than one set; the distributor shares, the running set is taken over (no 0 W)."""
    await _install_with_p1(hass, fake_sets)
    await _add_second_set(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    assert control.live_blockers() == []
    fake_sets.writes.clear()
    await _switch(hass, True)
    for _ in range(5):
        await _p1(hass, freezer, 300)
    assert hass.states.get("switch.zephyr_control").state == "on"
    assert control.engine.distributor.takeover is not None  # the running set taken over
    assert not [p for _, p in fake_sets.writes if p.get("outputLimit") == 0 and p.get("inputLimit") == 0]


async def test_second_set_while_live_stays_live(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    await _add_second_set(hass, fake_sets)
    for _ in range(20):
        await _p1(hass, freezer, 300)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    # M7c: live goes on with both sets (it went back to shadow while live had only one set).
    assert not control.shadow
    assert hass.states.get("switch.zephyr_control").state == "on"


async def test_second_controller_seen_after_a_write_without_limits(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    # Scan #3: after gridReverse or SOC limits the check used that last write, which has no
    # limits, so another system could drive the set unseen.
    from custom_components.zephyr.core.zensdk import grid_reverse_command

    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 20)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    writer = next(iter(control.writers.values()))
    assert await writer.send_now(grid_reverse_command(False))
    assert writer.last_props == {"gridReverse": 2} and writer.last_limits is not None
    for i in range(2):
        fake_sets.answers["10.0.0.10"]["properties"].update({"outputLimit": 1500, "inputLimit": 0})
        fake_sets.answers["10.0.0.10"]["timestamp"] = 1795500000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    await hass.async_block_till_done()
    assert hass.states.get("switch.zephyr_control").state == "off"
    foreign = [e for e in control.log if e.get("event") == "foreign_report"]
    assert foreign and foreign[-1]["last_write"] == ["gridReverse"]


async def test_repeated_smartmode_fallback_gives_a_repair(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # Scan #4: a set that keeps falling back to smartMode 0 was only counted; now a repair at 4 per hour.
    from homeassistant.helpers import issue_registry as ir

    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 20)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    key, writer = next(iter(control.writers.items()))
    props = fake_sets.answers["10.0.0.10"]["properties"]
    stamp = 1795500000
    for fallback in range(4):
        # The set reports ZEPHYR's limits but smartMode 0, three reports in a row (one fall-back) ...
        for _ in range(3):
            sent = writer.last_limits
            props.update({"inputLimit": sent["inputLimit"], "outputLimit": sent["outputLimit"], "smartMode": 0})
            stamp += 1
            fake_sets.answers["10.0.0.10"]["timestamp"] = stamp
            await _p1(hass, freezer, 20, seconds=10)
        assert len(writer.stats.smartmode_reverted) == fallback + 1
        # ... then back in RAM.
        props["smartMode"] = 1
        stamp += 1
        fake_sets.answers["10.0.0.10"]["timestamp"] = stamp
        await _p1(hass, freezer, 20, seconds=10)
    assert hass.states.get("switch.zephyr_control").state == "on"  # not a second controller
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"smartmode_reverted_{key}")
    assert issue is not None and issue.translation_placeholders == {"number": "1", "count": "4"}
    assert [e for e in control.log if e.get("event") == "smartmode_reverted"]
    # An hour without a fall-back: the repair goes away.
    for _ in range(7):
        stamp += 1
        fake_sets.answers["10.0.0.10"]["timestamp"] = stamp
        sent = writer.last_limits
        props.update({"inputLimit": sent["inputLimit"], "outputLimit": sent["outputLimit"]})
        await _p1(hass, freezer, 20, seconds=600)
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"smartmode_reverted_{key}") is None


async def test_live_waits_while_another_system_still_drives_the_set(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    # Scan #5: in shadow mode ZEPHYR writes nothing; changing limits are another system's.
    await _install_with_p1(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    answer = fake_sets.answers["10.0.0.10"]
    for i, watts in enumerate((900, 1200)):
        answer["properties"].update({"outputLimit": watts, "inputLimit": 0})
        answer["timestamp"] = 1795500000 + i
        await _p1(hass, freezer, 300, seconds=10)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    blockers = control.live_blockers()
    assert "set 1 is controlled by another system" in blockers
    # The switch state is not written again for every P1 reading while it lasts.
    state = hass.states.get("switch.zephyr_control")
    await _p1(hass, freezer, 300, seconds=10)
    assert hass.states.get("switch.zephyr_control").last_updated == state.last_updated
    with pytest.raises(HomeAssistantError):
        await _switch(hass, True)
    assert [e for e in control.log if e.get("event") == "foreign_in_shadow"]
    change = control.foreign_changes[-1]  # what changed, for the small-power card
    assert change.limit in ("input", "output") and change.from_w != change.to_w
    # Five quiet minutes later live can start.
    for _ in range(31):
        await _p1(hass, freezer, 300, seconds=10)
    assert control.live_blockers() == []
    await _switch(hass, True)
    assert hass.states.get("switch.zephyr_control").state == "on"


async def test_own_zero_when_leaving_live_is_not_another_system(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    await _install_with_p1(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, False)
    answer = fake_sets.answers["10.0.0.10"]
    answer["properties"].update({"outputLimit": 0, "inputLimit": 0})  # the set shows ZEPHYR's 0 W
    answer["timestamp"] = 1795500100
    await _p1(hass, freezer, 300, seconds=5)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    assert control.live_blockers() == []


async def test_live_off_with_two_sets_zeros_both(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """M7c §5: switching live off sets every set to 0 W, not only set 1."""
    await _install_with_p1(hass, fake_sets)
    await _add_second_set(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    fake_sets.writes.clear()
    await _switch(hass, False)
    zeros = {serial for serial, p in fake_sets.writes if p.get("outputLimit") == 0 and p.get("inputLimit") == 0}
    assert len(zeros) == 2


async def test_foreign_writer_on_set_2_stops_live(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """M7c §7: the check per set runs against that set's own last command: another system on set 2 is seen there."""
    fake_sets.apply = True
    await _install_with_p1(hass, fake_sets)
    await _add_second_set(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(20):
        await _p1(hass, freezer, 2500)
    assert [p for serial, p in fake_sets.writes if serial == "EEB4AEXAMPLE002"], "set 2 should be in use"
    assert hass.states.get("switch.zephyr_control").state == "on"
    fake_sets.apply = False  # the other system holds set 2, and the set delivers what it says
    fake_sets.answers["10.0.0.11"]["properties"].update(
        {"outputLimit": 1234, "inputLimit": 0, "smartMode": 1, "outputHomePower": 1234, "packInputPower": 1260, "acMode": 2}
    )
    fake_sets.answers["10.0.0.11"]["timestamp"] = 1795600000
    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await _p1(hass, freezer, 20)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    seen = [e for e in control.log if e.get("event") == "foreign_report"]
    assert seen and seen[-1]["set"] == 2 and seen[-1]["reported"] == [0, 1234]
    # The other system keeps holding set 2 while ZEPHYR rewrites it: the second check is not
    # postponed by those rewrites, live stops within the window.
    for i in range(1, 6):
        fake_sets.answers["10.0.0.11"]["timestamp"] = 1795600000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    assert hass.states.get("switch.zephyr_control").state == "off"


async def test_distributor_switching_a_set_off_is_not_foreign(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """M7c §7: the distributor takes set 2 off again; its own 0 W is no second controller."""
    fake_sets.apply = True
    await _install_with_p1(hass, fake_sets)
    await _add_second_set(hass, fake_sets)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(20):
        await _p1(hass, freezer, 2500)
    for _ in range(60):
        await _p1(hass, freezer, 50)
    assert hass.states.get("switch.zephyr_control").state == "on"
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    assert not [e for e in control.log if e.get("event") == "foreign_report"]


async def test_recorder_load(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPDRACHT-recorder-belasting: the reason is a code that changes only with the decision; with two
    sets the power and setpoint per set are on; the reason's text is not recorded."""
    from homeassistant.helpers import entity_registry as er

    from custom_components.zephyr.sensor import ZephyrControlSensor

    await _install_with_p1(hass, fake_sets)
    for _ in range(10):
        await _p1(hass, freezer, 300)
    states: list[str] = []

    @callback
    def seen(event: Any) -> None:
        if event.data["entity_id"] == "sensor.zephyr_reason":
            states.append(event.data["new_state"].state)

    hass.bus.async_listen("state_changed", seen)
    for watts in (300, 305, 300, 295, 302, 298, 304, 300):  # the same decision, other numbers
        await _p1(hass, freezer, watts)
    assert states == []
    assert {"text", "params"} <= ZephyrControlSensor._unrecorded_attributes
    await _add_second_set(hass, fake_sets)
    registry = er.async_get(hass)
    for key in ("power", "setpoint"):
        item = registry.async_get(f"sensor.zephyr_set_2_{key}")
        assert item is not None and item.disabled_by is None, key


async def test_sets_view_shows_the_distributor_per_set(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """M7c §11: with two sets, zephyr/sets has per set what the distributor does with it."""
    await _install_with_p1(hass, fake_sets)
    await _add_second_set(hass, fake_sets)
    for _ in range(5):
        await _p1(hass, freezer, 300)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/sets"})
    sets = (await client.receive_json())["result"]["sets"]
    assert len(sets) == 2
    for item in sets:
        dist = item["distributor"]
        assert dist is not None and {"setpoint", "active", "failed_starts", "learned_start_s"} <= set(dist)


async def test_another_system_flipping_acmode_stops_live(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Scan #4: the limits are ZEPHYR's, but the set runs in the other direction (acMode): another system."""
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    writer = next(iter(control.writers.values()))
    writer.last_ac_mode, writer.ac_mode_at = 2, writer.last_at - 60 if writer.last_at else 0.0
    sent = writer.last_limits or {"inputLimit": 0, "outputLimit": 0}
    for i in range(2):
        fake_sets.answers["10.0.0.10"]["properties"].update(
            {
                "inputLimit": sent["inputLimit"],
                "outputLimit": sent["outputLimit"],
                "acMode": 1,
                "gridInputPower": 600,
                "packInputPower": 0,
                "outputPackPower": 580,
                "outputHomePower": 0,
            }
        )
        fake_sets.answers["10.0.0.10"]["timestamp"] = 1795700000 + i
        freezer.tick(timedelta(seconds=30))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 300)
    await hass.async_block_till_done()
    foreign = [e for e in control.log if e.get("event") == "foreign_report"]
    assert any(e.get("ac_mode_sent") == 2 and e.get("ac_mode") == 1 for e in foreign)
    assert hass.states.get("switch.zephyr_control").state == "off"


async def test_set_doing_less_than_its_limit_is_a_shortfall_not_a_second_controller(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """OPDRACHT-set-vermogen-temperatuur §2.2: the set reports ZEPHYR's limit but delivers far less
    (heat). A shortfall in the log and the diagnosis; live stays on, no foreign report."""
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    control = entry.runtime_data.control
    writer = next(iter(control.writers.values()))
    for i in range(16):
        sent = writer.last_limits or {"inputLimit": 0, "outputLimit": 0}
        fake_sets.answers["10.0.0.10"]["properties"].update(
            {
                "inputLimit": sent["inputLimit"],
                "outputLimit": sent["outputLimit"],
                "acMode": writer.last_ac_mode or 2,
                "gridInputPower": 0,
                "packInputPower": 110,
                "outputPackPower": 0,
                "outputHomePower": 100,
                "hyperTmp": 3231,  # 50.0 °C
            }
        )
        fake_sets.answers["10.0.0.10"]["timestamp"] = 1795800000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 300)
    events = [e for e in control.log if e.get("event") == "shortfall"]
    assert events and events[0]["phase"] == "start" and events[0]["cause"] == "heat"
    assert not [e for e in control.log if e.get("event") == "foreign_report"]
    assert hass.states.get("switch.zephyr_control").state == "on"
    diag = await async_get_config_entry_diagnostics(hass, entry)
    shortfall = diag["sets"][0]["shortfall"]
    assert shortfall["shortfall_24h"] == 1 and shortfall["active"]["inv_temp_max_c"] == 50.0
    assert diag["sets"][0]["history"]["columns"][-2:] == ["inv_temp_c", "pack_temp_max_c"]
    # Diagnose 4-12: a reload hands the running period over; a restart brings it back as ended at the stop.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    watch = next(iter(entry.runtime_data.control.shortfalls.values()))
    assert watch.period is not None and watch.period.cause == "heat"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    for handover in hass.data.get("zephyr_handover", {}).values():
        if handover.cancel is not None:
            handover.cancel()
    hass.data.pop("zephyr_handover", None)  # a restart: nothing parked, only the store
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    watch = next(iter(entry.runtime_data.control.shortfalls.values()))
    assert watch.period is None and len(watch.periods) == 1
    assert watch.periods[0].cause == "heat" and watch.periods[0].end is not None
    assert watch.view(time.monotonic())["shortfall_24h"] == 1


async def test_sets_view_shows_a_running_shortfall(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """OPDRACHT-tekort-paneel-data: zephyr/sets passes the set's shortfall on (null without a watch)."""
    await _install_with_p1(hass, fake_sets)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    control = entry.runtime_data.control
    client = await hass_ws_client(hass)
    key = next(iter(control.writers))
    control.shortfalls.pop(key, None)
    await client.send_json_auto_id({"type": "zephyr/sets"})
    assert (await client.receive_json())["result"]["sets"][0]["shortfall"] is None

    await _p1(hass, freezer, 300)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 300)
    writer = control.writers[key]
    for i in range(16):
        sent = writer.last_limits or {"inputLimit": 0, "outputLimit": 0}
        fake_sets.answers["10.0.0.10"]["properties"].update(
            {
                "inputLimit": sent["inputLimit"],
                "outputLimit": sent["outputLimit"],
                "acMode": writer.last_ac_mode or 2,
                "gridInputPower": 0,
                "packInputPower": 110,
                "outputPackPower": 0,
                "outputHomePower": 100,
                "hyperTmp": 3231,  # 50.0 °C
            }
        )
        fake_sets.answers["10.0.0.10"]["timestamp"] = 1795900000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 300)
    client = await hass_ws_client(hass)  # the first connection timed out while the clock moved
    await client.send_json_auto_id({"type": "zephyr/sets"})
    shortfall = (await client.receive_json())["result"]["sets"][0]["shortfall"]
    assert shortfall["shortfall_24h"] == 1
    active = shortfall["active"]
    assert active["cause"] == "heat" and active["direction"] == "deliver" and active["end"] is None
    assert active["start"].endswith("+00:00")  # ISO with a time zone


async def test_preferred_set_from_the_panel(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-verdeler-voorkeursset: chosen by number, live in the distributor and in zephyr/sets."""
    entry = await _install_with_p1(hass, fake_sets)
    await _add_second_set(hass, fake_sets)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    fields = {f["key"]: f for g in (await client.receive_json())["result"]["groups"] for f in g["fields"]}
    assert [c["value"] for c in fields["preferred_set"]["choices"]] == ["", "1", "2"]
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"preferred_set": "7"}})
    assert (await client.receive_json())["result"]["errors"] == {"preferred_set": "unknown_choice"}
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"preferred_set": "2"}})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.runtime_data.control.engine.distributor.preferred == 2
    await client.send_json_auto_id({"type": "zephyr/sets"})
    view = (await client.receive_json())["result"]
    assert [s["preferred"] for s in view["sets"]] == [False, True]
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"preferred_set": ""}})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    assert "preferred_set" not in hass.config_entries.async_entries(DOMAIN)[0].options
    assert hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control.engine.distributor.preferred is None
