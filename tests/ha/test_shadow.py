"""Shadow mode: ZEPHYR computes with the P1 meter but writes nothing."""

from __future__ import annotations

import time
from datetime import timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets

P1 = "sensor.p1_meter_power"


async def _install_with_p1(hass: HomeAssistant, fake_sets: FakeSets, fixture: str = "deliver_760") -> config_entries.ConfigEntry[Any]:
    fake_sets.add("10.0.0.10", fixture)
    hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.10"})
    entry = result["result"]
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    # The P1 sensor is suggested automatically.
    suggested = next(k.description["suggested_value"] for k in result["data_schema"].schema if k == "p1_entity")
    assert suggested == P1
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return hass.config_entries.async_entries(DOMAIN)[0]


async def _p1(hass: HomeAssistant, freezer: FrozenDateTimeFactory, watts: float, seconds: float = 1.0) -> None:
    freezer.tick(timedelta(seconds=seconds))
    hass.states.async_set(P1, str(watts), {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_shadow_mode_computes_and_writes_nothing(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    assert hass.states.get("select.zephyr_mode").state == "zero_meter"
    assert hass.states.get("sensor.zephyr_control").state == "shadow"
    for _ in range(6):
        await _p1(hass, freezer, 300)
    # Set delivers 760 W (measured), house still imports 300 W → ZEPHYR would deliver about 1045 W.
    setpoint = float(hass.states.get("sensor.zephyr_setpoint").state)
    assert -1100 <= setpoint <= -1000
    assert hass.states.get("sensor.zephyr_action").state == "deliver"
    control = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.control
    assert float(next(iter(control.result.targets.values()))) == setpoint
    assert hass.states.get("binary_sensor.zephyr_p1_ok").state == "on"
    # SPEC-zephyr-control Z4: the room left on the grid and the solar surplus, for other loads.
    room = control.grid_room()
    headroom = hass.states.get("sensor.zephyr_grid_headroom")
    assert headroom is not None and float(headroom.state) == room["headroom_w"] > 0
    assert room["headroom_w"] == round((control.engine.grid_guard.limit_a - 300 / 230) * 230)
    assert hass.states.get("sensor.zephyr_solar_surplus").state == "0"  # the house imports
    assert hass.states.get("binary_sensor.zephyr_negative_price").state == "off"
    reason = hass.states.get("sensor.zephyr_reason")
    assert reason.state == "delivering" and ("Levert" in reason.attributes["text"] or "Delivering" in reason.attributes["text"])
    assert fake_sets.writes == []


async def test_p1_silence_is_detected(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _install_with_p1(hass, fake_sets)
    for watts in (300, 310, 305, 300):  # a meter with a new value every second
        await _p1(hass, freezer, watts)
    for _ in range(12):
        freezer.tick(timedelta(seconds=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.zephyr_p1_ok").state == "off"
    assert hass.states.get("sensor.zephyr_setpoint").state == "0"
    assert hass.states.get("sensor.zephyr_reason").state == "p1_stale"


async def test_standby_mode_and_restore(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await hass.services.async_call("select", "select_option", {"entity_id": "select.zephyr_mode", "option": "standby"}, blocking=True)
    await _p1(hass, freezer, 500)
    assert hass.states.get("sensor.zephyr_action").state == "standby"
    assert hass.states.get("sensor.zephyr_setpoint").state == "0"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("select.zephyr_mode").state == "standby"


async def test_decisions_in_diagnostics(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    for watts in (300, 300, 300, -400, -400, -400):
        await _p1(hass, freezer, watts, seconds=2)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    control = diag["control"]
    assert control["shadow"] is True
    assert control["p1_entity"] == P1
    assert control["decisions"]
    # Shadow: nothing sent. Compact lines (diagnostics option B): "sent" only with commands, the
    # mode only when it changed.
    assert all(d.get("sent", False) is False for d in control["decisions"] if "event" not in d)
    decisions = [d for d in control["decisions"] if "event" not in d]
    assert decisions[0]["mode"] == "zero_meter" and sum(1 for d in decisions if "mode" in d) == 1
    # The twin: the virtual grid next to the measured one, and its energy tally.
    assert control["twin"] is not None
    assert {"p1_measured", "battery_real", "soc_twin"} <= set(control["decisions"][-1])
    # Own SOC of the twin (OPDRACHT-tweeling-soc-profiel): from the set's capacity, with the day so far.
    twin = control["twin"]
    assert twin["soc_twin"] is not None and twin["energy_twin_kwh"] > 0
    assert twin["days"] and twin["days"][-1]["complete"] is False
    # BEVINDING-firmware-210: the watched fields per set (the fixture: firmware before 2.0.5).
    watched = diag["sets"][0]["new_fields"]
    assert watched["now"].get("smartMode") is not None and "derateFlag" not in watched["now"]
    assert "10.0.0.10" not in str(diag)


async def test_soc_limits_in_options(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, "min_soc": 15, "max_soc": 100})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    settings = (await async_get_config_entry_diagnostics(hass, entry))["control"]["settings"]
    assert (settings["min_soc"], settings["max_soc"]) == (15.0, 100.0)


IMPORT = "sensor.electricity_meter_power_consumption"
EXPORT = "sensor.electricity_meter_power_production"
KW = {"device_class": "power", "unit_of_measurement": "kW"}


async def test_missing_p1_raises_repair_until_chosen(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    fake_sets.add("10.0.0.10", "deliver_760")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.10"})
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "p1_missing") is not None
    entry = hass.config_entries.async_entries(DOMAIN)[0]

    hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"p1_source": "single"})
    assert result["errors"] == {"base": "p1_missing"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"p1_source": "single", "p1_entity": P1})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, "p1_missing") is None


async def test_p1_as_import_and_export(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    fake_sets.add("10.0.0.10", "deliver_760")
    hass.states.async_set(IMPORT, "0.300", KW)
    hass.states.async_set(EXPORT, "0.000", KW)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.10"})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = {
        str(k): k.description["suggested_value"] for k in result["data_schema"].schema if k in ("p1_import_entity", "p1_export_entity")
    }
    assert suggested == {"p1_import_entity": IMPORT, "p1_export_entity": EXPORT}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_source": "import_export", "p1_import_entity": IMPORT}
    )
    assert result["errors"] == {"base": "p1_pair_incomplete"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_source": "import_export", "p1_import_entity": IMPORT, "p1_export_entity": EXPORT}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    for _ in range(6):
        freezer.tick(timedelta(seconds=1))
        # One telegram: both sensors report, also when the values stay the same.
        hass.states.async_set(IMPORT, "0.300", KW, force_update=True)
        hass.states.async_set(EXPORT, "0.000", KW, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        freezer.tick(timedelta(seconds=0.3))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    # Same situation as the single-sensor test: 300 W import while the set delivers 760 W.
    setpoint = float(hass.states.get("sensor.zephyr_setpoint").state)
    assert -1100 <= setpoint <= -1000
    assert hass.states.get("binary_sensor.zephyr_p1_ok").state == "on"
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["p1_entity"] == f"{IMPORT} - {EXPORT}"
    assert fake_sets.writes == []


async def test_pair_is_default_and_wins_when_only_pair_given(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    fake_sets.add("10.0.0.10", "deliver_760")
    hass.states.async_set(IMPORT, "0.300", KW)
    hass.states.async_set(EXPORT, "0.000", KW)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.10"})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    default = next(k.default() for k in result["data_schema"].schema if k == "p1_source")
    assert default == "import_export"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_source": "single", "p1_import_entity": IMPORT, "p1_export_entity": EXPORT}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["p1_source"] == "import_export"


async def test_single_phase_pair_is_suggested(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    fake_sets.add("10.0.0.10", "deliver_760")
    imp, exp = "sensor.power_consumed_phase_1", "sensor.power_produced_phase_1"
    hass.states.async_set(imp, "0.3", KW)
    hass.states.async_set(exp, "0.0", KW)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "10.0.0.10"})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = {
        str(k): k.description["suggested_value"] for k in result["data_schema"].schema if k in ("p1_import_entity", "p1_export_entity")
    }
    assert suggested == {"p1_import_entity": imp, "p1_export_entity": exp}
    # With a second phase the per-phase sensors are not the total: no suggestion.
    hass.states.async_set("sensor.power_consumed_phase_2", "0.1", KW)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = {
        str(k): k.description["suggested_value"] for k in result["data_schema"].schema if k in ("p1_import_entity", "p1_export_entity")
    }
    assert suggested == {"p1_import_entity": None, "p1_export_entity": None}


def _pair_suggestion(result: Any) -> dict[str, Any]:
    keys = ("p1_import_entity", "p1_export_entity")
    return {str(k): k.description["suggested_value"] for k in result["data_schema"].schema if k in keys}


async def test_set_device_hangs_under_the_installation(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    # HA 2026.11: via_device is deprecated; the link must still be the installation device.
    from homeassistant.helpers import device_registry as dr

    entry = await _install_with_p1(hass, fake_sets)
    registry = dr.async_get(hass)
    installation = registry.async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    sets = [d for d in dr.async_entries_for_config_entry(registry, entry.entry_id) if d.id != installation.id]
    assert installation is not None and sets
    assert all(d.via_device_id == installation.id for d in sets)


async def test_shadow_today_and_profile_warning(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """OPDRACHT-tweeling-soc-profiel: the line *ZEPHYR tegen huidige regeling* for the panel, and the
    warning after 3 days above the profile."""
    from custom_components.zephyr.planner_runner import ISSUE_PROFILE_LOW, PlanRunner

    entry = await _install_with_p1(hass, fake_sets)
    for watts in (300, 320, 310):
        await _p1(hass, freezer, watts, 5.0)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/stroom"})
    shadow = (await client.receive_json())["result"]["shadow_today"]
    assert shadow is not None and shadow["calculated"] is True and "import_kwh_zephyr" in shadow

    planner = entry.runtime_data.planner or PlanRunner(hass, entry.entry_id, dict(entry.options), entry.runtime_data)
    profile = planner.profile
    for _ in range(5):
        for h in range(24):
            profile.learn("workday", h, 0.5)
    for d in range(1, 5):
        for h in range(24):
            profile.learn("workday", h, 0.8, f"2026-12-0{d}")
    planner._check_profile()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_PROFILE_LOW) is not None
    for d in (5, 6):
        for h in range(24):
            profile.learn("workday", h, 0.5, f"2026-12-0{d}")
    planner._check_profile()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_PROFILE_LOW) is None


async def test_failed_starts_raise_an_issue(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPDRACHT-SPOED §3: a repair issue above 3 failed starts in an hour, gone at 3 or fewer."""
    from custom_components.zephyr.control import ISSUE_START_FAILURES

    entry = await _install_with_p1(hass, fake_sets)
    control = entry.runtime_data.control
    key = next(iter(entry.runtime_data.coordinators))
    now = time.monotonic()
    control.engine.distributor._state(key).failed_at = [now - 10 * i for i in range(4)]
    control._starts_checked = -1e9
    control._watch_starts(now)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_START_FAILURES)
    assert issue is not None and issue.translation_placeholders == {"count": "4", "sets": "1"}
    control.engine.distributor._state(key).failed_at = [now]
    control._starts_checked = -1e9
    control._watch_starts(now + 31)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_START_FAILURES) is None


async def test_twin_cost_per_quarter(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPEN 2.13: each closed quarter prices the grid of the current system and of the twin."""
    entry = await _install_with_p1(hass, fake_sets)
    for watts in (300, 320, 310):
        await _p1(hass, freezer, watts, 5.0)
    control = entry.runtime_data.control
    costs = entry.runtime_data.costs
    engine = control.engine
    saved = list(costs.current)
    try:
        costs.current[:] = [{"start": "2026-12-05T10:00:00+01:00", "buy": 0.30, "sell": 0.10}]
        control.on_cost_quarter()  # the first: only remembers the tallies
        engine.tally_measured.import_wh += 1000
        engine.tally_virtual.import_wh += 400
        engine.tally_virtual.export_wh += 100
        costs.current.append({"start": "2026-12-05T10:15:00+01:00", "buy": 0.20, "sell": 0.05})
        control.on_cost_quarter()
        control.on_cost_quarter()  # the same quarter again: not counted twice
        assert engine._twin_eur == pytest.approx([0.20, 0.4 * 0.20 - 0.1 * 0.05], abs=0.005)  # the P1 keeps counting
        assert engine.twin_content_value == pytest.approx((0.30 + 0.20) / 2 * 0.9)
    finally:
        costs.current[:] = saved
