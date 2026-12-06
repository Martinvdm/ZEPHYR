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
