"""Live control after a restart: shadow mode for a new installation, live stays live."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
    mock_restore_cache_with_extra_data,
)

from custom_components.zephyr import async_migrate_entry
from custom_components.zephyr.const import DOMAIN

from .conftest import FakeSets
from .test_shadow import P1, _install_with_p1

SWITCH = "switch.zephyr_control"


async def _restart(hass: HomeAssistant, entry: Any, state: str = "on") -> None:
    """Unload, put the switch's last state in the restore cache (as after a restart), set up again."""
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    mock_restore_cache(hass, [State(SWITCH, state)])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _run(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: int) -> None:
    for _ in range(seconds // 5):
        freezer.tick(timedelta(seconds=5))
        hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


async def test_new_installation_starts_in_shadow_mode(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _run(hass, freezer, 30)
    assert hass.states.get(SWITCH).state == "off"
    assert entry.runtime_data.control.shadow


async def test_live_stays_live_after_a_restart(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _restart(hass, entry)
    await _run(hass, freezer, 30)  # as soon as the P1 reports and the set is online
    assert not entry.runtime_data.control.shadow
    assert hass.states.get(SWITCH).state == "on"


async def test_test_phase_setting_keeps_it_off(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "live_off_after_restart": True})
    await hass.async_block_till_done()
    await _restart(hass, entry)
    await _run(hass, freezer, 30)
    assert entry.runtime_data.control.shadow
    assert ir.async_get(hass).async_get_issue(DOMAIN, "live_off_after_restart") is not None


async def test_not_resumed_when_the_set_stays_away(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    fake_sets.fail("10.0.0.10")
    await _restart(hass, entry)
    await _run(hass, freezer, 11 * 60)
    assert entry.runtime_data.control.shadow
    assert ir.async_get(hass).async_get_issue(DOMAIN, "live_not_resumed") is not None


async def test_resume_goes_on_after_ten_minutes(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # 28-11: the set stayed away longer than 10 minutes after a restart; ZEPHYR gave up and the
    # switch stayed off, also after the next restart. Now it keeps trying and goes live by itself.
    entry = await _install_with_p1(hass, fake_sets)
    answer = fake_sets.answers["10.0.0.10"]
    fake_sets.fail("10.0.0.10")
    await _restart(hass, entry)
    await _run(hass, freezer, 11 * 60)
    control = entry.runtime_data.control
    assert control.shadow and control.wanted_live
    assert control.live_history[-1]["event"] == "not_resumed"
    fake_sets.answers["10.0.0.10"] = answer
    await _run(hass, freezer, 90)
    assert not control.shadow
    assert hass.states.get(SWITCH).state == "on"
    assert ir.async_get(hass).async_get_issue(DOMAIN, "live_not_resumed") is None
    assert control.live_history[-1]["reason"] == "resumed"


async def test_wish_survives_a_restart_while_resuming(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # The state was off (still resuming), but the user wanted live: the next start resumes.
    entry = await _install_with_p1(hass, fake_sets)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    mock_restore_cache_with_extra_data(hass, [(State(SWITCH, "off"), {"wanted_live": True})])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _run(hass, freezer, 30)
    assert not entry.runtime_data.control.shadow


async def test_switched_off_stays_off(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    mock_restore_cache_with_extra_data(hass, [(State(SWITCH, "on"), {"wanted_live": False})])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _run(hass, freezer, 30)
    assert entry.runtime_data.control.shadow


async def test_live_history_is_kept_over_a_restart(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _run(hass, freezer, 10)
    await hass.services.async_call("switch", "turn_on", {"entity_id": SWITCH}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": SWITCH}, blocking=True)
    await hass.async_block_till_done()
    state = hass.states.get(SWITCH)
    assert state.attributes["last_shadow_reason"] == "user"
    assert state.attributes["wanted_live"] is False
    await _restart(hass, entry, "off")
    history = entry.runtime_data.control.live_history
    assert [(e["event"], e["reason"]) for e in history][-2:] == [("live", "user"), ("shadow", "user")]


async def test_migration_turns_the_test_phase_setting_off(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=1, minor_version=1, options={"live_off_after_restart": True, "p1_entity": P1})
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 5 and entry.options["live_off_after_restart"] is False and entry.options["p1_entity"] == P1


async def test_migration_drops_table_fields(hass: HomeAssistant) -> None:
    """1.3 (P4): tax, VAT and bonus come from the table; with a supplier the stored margins go."""
    options = {
        "tariff_supplier": "tibber",
        "tariff_energy_tax": 0.1,
        "tariff_vat": 21.0,
        "tariff_solar_bonus": 0.0,
        "tariff_markup_import": 0.0,
        "tariff_markup_export": 0.0,
        "tariff_fixed_month": 5.0,
    }
    entry = MockConfigEntry(domain=DOMAIN, version=1, minor_version=2, options=options)
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 5 and dict(entry.options) == {"tariff_supplier": "tibber", "tariff_fixed_month": 5.0, "grid_phases": "1"}
    own = MockConfigEntry(domain=DOMAIN, version=1, minor_version=2, options={"tariff_markup_import": 0.02, "tariff_vat": 21.0})
    own.add_to_hass(hass)
    assert await async_migrate_entry(hass, own)
    assert dict(own.options) == {"tariff_markup_import": 0.02, "grid_phases": "1"}


async def test_migration_sets_the_grid_connection_from_the_phase_sensors(hass: HomeAssistant) -> None:
    """1.4: who filled in per-phase sensors has three phases; the rest one (Bjorn 1-12)."""
    three = MockConfigEntry(domain=DOMAIN, version=1, minor_version=3, options={"p1_l2_entity": "sensor.l2"})
    one = MockConfigEntry(domain=DOMAIN, version=1, minor_version=3, options={"p1_entity": P1})
    kept = MockConfigEntry(domain=DOMAIN, version=1, minor_version=3, options={"grid_phases": "1", "p1_l1_entity": "sensor.l1"})
    for entry in (three, one, kept):
        entry.add_to_hass(hass)
        assert await async_migrate_entry(hass, entry)
        assert entry.minor_version == 5
    assert three.options["grid_phases"] == "3"
    assert one.options["grid_phases"] == "1"
    assert kept.options["grid_phases"] == "1" and kept.options["p1_l1_entity"] == "sensor.l1"


async def test_command_left_running_in_shadow_mode_is_stopped(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """SPEC-planner §7: live before the restart, now waiting in shadow mode, the set still delivers
    760 W from its last command → after a minute 0 W once, with a melding."""
    entry = await _install_with_p1(hass, fake_sets)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "live_off_after_restart": True})
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    # Scan #17: 760 W was ZEPHYR's own last command of this set (kept in the writes store).
    next(iter(control.writers.values())).last_limits = {"inputLimit": 0, "outputLimit": 760}
    await _restart(hass, entry)
    fake_sets.writes.clear()
    await _run(hass, freezer, 30)
    assert fake_sets.writes == []  # not within the first minute
    await _run(hass, freezer, 45)
    assert [p for _, p in fake_sets.writes] == [{"inputLimit": 0, "outputLimit": 0, "smartMode": 1}]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "leftover_stopped")
    assert issue is not None and issue.translation_placeholders == {"power": "760"}
    assert entry.runtime_data.control.leftover_stopped[0]["deliver"] == 760
    await _run(hass, freezer, 60)
    assert len(fake_sets.writes) == 1  # once


async def test_fixed_value_that_was_not_zephyrs_own_is_left_alone(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """Scan #17: another system holds 760 W; ZEPHYR's own last command was something else → left alone."""
    entry = await _install_with_p1(hass, fake_sets)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "live_off_after_restart": True})
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    next(iter(control.writers.values())).last_limits = {"inputLimit": 0, "outputLimit": 300}
    await _restart(hass, entry)
    fake_sets.writes.clear()
    await _run(hass, freezer, 120)
    assert fake_sets.writes == []


async def test_command_of_another_system_is_left_alone(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    hass.config_entries.async_update_entry(entry, options={**entry.options, "live_off_after_restart": True})
    await hass.async_block_till_done()
    await _restart(hass, entry)
    fake_sets.writes.clear()
    await _run(hass, freezer, 20)
    fake_sets.add("10.0.0.10", "deliver_760", outputLimit=500)  # someone else writes a new limit
    await _run(hass, freezer, 90)
    assert fake_sets.writes == [] and ir.async_get(hass).async_get_issue(DOMAIN, "leftover_stopped") is None


async def test_live_resumed_in_time_writes_no_extra_zero(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await _restart(hass, entry)
    await _run(hass, freezer, 120)
    assert not entry.runtime_data.control.shadow and entry.runtime_data.control.leftover_stopped == []


async def test_migration_drops_the_price_window(hass: HomeAssistant) -> None:
    """1.5 (0.8.152): expensive hours, reserve and minimum price of zero-meter control are gone."""
    options = {"p1_entity": P1, "grid_phases": "1", "expensive_hours": 4, "reserve_soc": 20, "min_price": 0.1, "min_soc": 15}
    entry = MockConfigEntry(domain=DOMAIN, version=1, minor_version=4, options=options)
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 5 and dict(entry.options) == {"p1_entity": P1, "grid_phases": "1", "min_soc": 15}
