"""The same set as a device of another integration (scan #6)."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics
from custom_components.zephyr.elsewhere import ISSUE_ID

from .conftest import FakeSets
from .test_shadow import _install_with_p1


def _other_device(hass: HomeAssistant, serial: str, **kwargs: object) -> dr.DeviceEntry:
    other = MockConfigEntry(domain="zendure_ha", title="Zendure")
    other.add_to_hass(hass)
    return dr.async_get(hass).async_get_or_create(config_entry_id=other.entry_id, **kwargs)  # type: ignore[arg-type]


async def test_same_set_in_another_integration_gives_a_repair(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID) is None
    device = _other_device(hass, serial, identifiers={("zendure_ha", serial.lower())}, name="SolarFlow 2400 AC")
    freezer.tick(timedelta(minutes=10, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID)
    assert issue is not None
    assert issue.translation_placeholders == {"sets": "1", "integrations": "zendure_ha"}
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["sets_elsewhere"] == [{"set": 1, "integration": "zendure_ha"}]
    assert serial not in str(diag["sets_elsewhere"]) and serial not in str(issue.translation_placeholders)
    # Removed from the other integration: the repair goes away.
    dr.async_get(hass).async_remove_device(device.id)
    freezer.tick(timedelta(minutes=10, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID) is None


async def test_serial_number_field_and_own_devices(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    # ZEPHYR's own set device carries the serial too: not counted.
    assert entry.runtime_data.elsewhere is not None
    entry.runtime_data.elsewhere.check()
    assert entry.runtime_data.elsewhere.found == []
    _other_device(hass, serial, identifiers={("zendure_ha", "abc")}, serial_number=serial)
    _other_device(hass, serial, identifiers={("zendure_ha", "other-set")}, name="Hyper 2000")
    entry.runtime_data.elsewhere.check()
    assert entry.runtime_data.elsewhere.found == [{"set": 1, "integration": "zendure_ha"}]


async def test_unload_removes_the_repair(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    serial = next(iter(entry.runtime_data.coordinators.values())).serial
    _other_device(hass, serial, identifiers={("zendure_ha", serial)})
    entry.runtime_data.elsewhere.check()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID) is not None
    await hass.config_entries.async_unload(entry.entry_id)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_ID) is None
