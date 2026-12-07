"""OPDRACHT-set-hangt-tekort-en-herstart §2.4: a set back from offline repeats its old limit."""

from __future__ import annotations

import copy
from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.zephyr.const import DOMAIN

from .conftest import FakeSets
from .test_live import _switch
from .test_shadow import _install_with_p1, _p1


async def _back_with_old_limit(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> dict:
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 20)
    answer = copy.deepcopy(fake_sets.answers["10.0.0.10"])
    fake_sets.fail("10.0.0.10")  # off with the button: 7 minutes without reports
    for _ in range(42):
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    answer["properties"].update({"outputLimit": 640, "inputLimit": 0})
    answer["messageId"] = 3  # counts from the start again
    fake_sets.answers["10.0.0.10"] = answer
    return answer


async def test_a_set_back_from_offline_with_its_old_limit_is_not_a_second_controller(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    answer = await _back_with_old_limit(hass, fake_sets, freezer)
    writes_before = len(fake_sets.writes)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    for i in range(9):
        answer["timestamp"] = 1795600000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
        # The set takes ZEPHYR's rewrite, as a set that just restarted does.
        if any(e.get("event") == "restart_rewrite" for e in control.log):
            written = fake_sets.writes[-1][1]
            answer["properties"].update({k: written[k] for k in ("inputLimit", "outputLimit") if k in written})
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    assert hass.states.get("switch.zephyr_control").state == "on"
    rewrites = [e for e in control.log if e.get("event") == "restart_rewrite"]
    assert len(rewrites) == 1 and rewrites[0]["reported"] == [0, 640]
    assert rewrites[0]["why"] == "offline" and rewrites[0]["gap_s"] >= 400
    key = next(iter(hass.config_entries.async_entries(DOMAIN)[0].runtime_data.coordinators))
    assert control.restart_rewrites_24h(key) == 1
    assert len(fake_sets.writes) > writes_before


async def test_the_old_limit_after_the_rewrite_counts_again(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    answer = await _back_with_old_limit(hass, fake_sets, freezer)
    for i in range(12):  # 2 minutes: the set keeps 640 W after ZEPHYR wrote its own again
        answer["properties"].update({"outputLimit": 640, "inputLimit": 0})
        answer["timestamp"] = 1795700000 + i
        freezer.tick(timedelta(seconds=10))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        await _p1(hass, freezer, 20)
    await hass.async_block_till_done()
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    assert [e for e in control.log if e.get("event") == "restart_rewrite"]  # first once its own again
    assert hass.states.get("switch.zephyr_control").state == "off"


async def _running(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> dict:
    await _install_with_p1(hass, fake_sets)
    await _p1(hass, freezer, 20)
    await _switch(hass, True)
    for _ in range(3):
        await _p1(hass, freezer, 20)
    return fake_sets.answers["10.0.0.10"]


async def _report(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, answer: dict, ts: int, message_id: int, p1: int = 5, **props: int
) -> None:
    answer["timestamp"] = ts
    answer["messageId"] = message_id
    answer["properties"].update(props)
    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await _p1(hass, freezer, p1)


async def test_message_id_wrapping_is_no_restart(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """§2.1: the sets count messageId 0–255; 255 → 0 every few minutes is no restart. A report that
    still shows ZEPHYR's previous limit (catching up) right after a wrap brings no rewrite."""
    answer = await _running(hass, fake_sets, freezer)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    key = next(iter(hass.config_entries.async_entries(DOMAIN)[0].runtime_data.coordinators))
    writer = control.writers[key]
    ts = 1795800000
    caught_up, last_own = 0, None
    for n in range(40):
        own = (int((writer.last_limits or {}).get("inputLimit", 0)), int((writer.last_limits or {}).get("outputLimit", 0)))
        # right after ZEPHYR changed its limit the set still shows the one before (15 s old)
        shown = last_own if last_own is not None and last_own != own else own
        caught_up += shown != own
        last_own = own
        ts += 10
        await _report(hass, freezer, answer, ts, (250 + n) % 256, p1=500 * (n % 2) - 100, inputLimit=shown[0], outputLimit=shown[1])
    assert caught_up >= 2  # the case is really there
    assert not [e for e in control.log if e.get("event") == "restart_rewrite"]
    assert control.restart_rewrites_24h(key) == 0


async def test_message_id_wrapping_keeps_control_on(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """The set shows ZEPHYR's own limit while messageId wraps 255 → 0 several times: nothing happens."""
    answer = await _running(hass, fake_sets, freezer)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    key = next(iter(hass.config_entries.async_entries(DOMAIN)[0].runtime_data.coordinators))
    writer = control.writers[key]
    ts = 1795850000
    for n in range(40):
        own = writer.last_limits or {}
        ts += 10
        await _report(
            hass,
            freezer,
            answer,
            ts,
            (240 + 7 * n) % 256,
            inputLimit=int(own.get("inputLimit", 0)),
            outputLimit=int(own.get("outputLimit", 0)),
        )
    assert not [e for e in control.log if e.get("event") in ("restart_rewrite", "foreign_report")]
    assert hass.states.get("switch.zephyr_control").state == "on"


async def test_a_big_message_id_drop_is_a_restart(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    answer = await _running(hass, fake_sets, freezer)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    await _report(hass, freezer, answer, 1795900000, 40000)
    await _report(hass, freezer, answer, 1795900010, 12, inputLimit=0, outputLimit=640)
    rewrites = [e for e in control.log if e.get("event") == "restart_rewrite"]
    assert len(rewrites) == 1 and rewrites[0]["why"] == "message_id_back"
    assert (rewrites[0]["id_before"], rewrites[0]["id_after"]) == (40000, 12)


async def test_a_timestamp_back_in_time_is_a_restart(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    answer = await _running(hass, fake_sets, freezer)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    await _report(hass, freezer, answer, 1795900000, 10)
    await _report(hass, freezer, answer, 1795899000, 11, inputLimit=0, outputLimit=640)
    rewrites = [e for e in control.log if e.get("event") == "restart_rewrite"]
    assert len(rewrites) == 1 and rewrites[0]["why"] == "ts_back"


async def test_a_real_second_controller_is_still_seen(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Another system writes its own limit every 20 s, no restart: seen as before, also right
    after a report that was only catching up."""
    answer = await _running(hass, fake_sets, freezer)
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    ts = 1796000000
    for n in range(24):
        ts += 10
        foreign = 333 if n % 4 < 2 else 377
        await _report(hass, freezer, answer, ts, (n * 7) % 256, inputLimit=0, outputLimit=foreign)
    assert not [e for e in control.log if e.get("event") == "restart_rewrite"]
    assert [e for e in control.log if e.get("event") == "foreign_report"]
