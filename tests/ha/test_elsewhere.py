"""The same set as a device of another integration (scan #6)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics
from custom_components.zephyr.elsewhere import ISSUE_ID

from .conftest import FakeSets
from .test_live import _p1, _switch
from .test_shadow import _install_with_p1


def _other_device(hass: HomeAssistant, **kwargs: object) -> tuple[MockConfigEntry, dr.DeviceEntry]:
    other = MockConfigEntry(domain="zendure_ha", title="Zendure")
    other.add_to_hass(hass)
    return other, dr.async_get(hass).async_get_or_create(config_entry_id=other.entry_id, **kwargs)  # type: ignore[arg-type]


async def _ten_minutes(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(minutes=10, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_in_shadow_mode_only_diagnostics_and_live_is_refused(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    # Shadow mode is meant to run next to another system: no repair, but live waits.
    entry = await _install_with_p1(hass, fake_sets)
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    _, device = _other_device(hass, identifiers={("zendure_ha", serial.lower())}, name="SolarFlow 2400 AC")
    await _ten_minutes(hass, freezer)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID) is None
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["sets_elsewhere"] == [{"set": 1, "integration": "zendure_ha"}]
    assert serial not in str(diag["sets_elsewhere"])
    for _ in range(3):
        await _p1(hass, freezer, 300)
    control = entry.runtime_data.control
    assert "set 1 is also in zendure_ha" in control.live_blockers()
    with pytest.raises(HomeAssistantError):
        await _switch(hass, True)
    # Removed from the other integration: live can start.
    dr.async_get(hass).async_remove_device(device.id)
    assert "set 1 is also in zendure_ha" not in control.live_blockers()


async def test_repair_when_it_turns_up_while_live(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    for _ in range(3):
        await _p1(hass, freezer, 300)
    await _switch(hass, True)
    _, device = _other_device(hass, identifiers={("zendure_ha", "abc")}, serial_number=serial)
    await _ten_minutes(hass, freezer)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID)
    assert issue is not None
    assert issue.translation_placeholders == {"sets": "1", "integrations": "zendure_ha"}
    assert serial not in str(issue.translation_placeholders)
    dr.async_get(hass).async_remove_device(device.id)
    await _ten_minutes(hass, freezer)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID) is None


async def test_disabled_integration_and_own_devices_do_not_count(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    elsewhere = entry.runtime_data.elsewhere
    assert elsewhere is not None
    elsewhere.check()
    assert elsewhere.found == []  # ZEPHYR's own set device carries the serial too
    other, _ = _other_device(hass, identifiers={("zendure_ha", serial)})
    _other_device(hass, identifiers={("zendure_ha", "other-set")}, name="Hyper 2000")
    elsewhere.check()
    assert elsewhere.found == [{"set": 1, "integration": "zendure_ha"}]
    await hass.config_entries.async_set_disabled_by(other.entry_id, ConfigEntryDisabler.USER)
    elsewhere.check()
    assert elsewhere.found == []


def test_identifiers_with_three_parts_and_one_config_entry() -> None:
    """HA 2026.12 allows identifiers (domain, id, entry) and has ``config_entry_id``: setup failed (0.8.198)."""
    from types import SimpleNamespace

    from custom_components.zephyr.elsewhere import _domains, _entry_ids, _matches

    device = SimpleNamespace(
        identifiers={("zendure_ha", "EEB4AEXAMPLE001", "entry1"), ("zephyr", "x")},
        serial_number=None,
        name="SolarFlow",
        name_by_user=None,
        config_entry_id="entry1",
        config_entries={"entry1"},
    )
    assert _domains(device) == {"zendure_ha", "zephyr"}  # type: ignore[arg-type]
    assert _matches(device, "eeb4aexample001")  # type: ignore[arg-type]
    assert _entry_ids(device) == ["entry1"]  # type: ignore[arg-type]
    old = SimpleNamespace(config_entries={"a"})
    assert _entry_ids(old) == ["a"]  # type: ignore[arg-type]
