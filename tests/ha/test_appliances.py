"""Planned appliances (B36) in Home Assistant."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_planner import PRICE, _set_prices, _setup, _test_day, _tick  # noqa: F401 (_test_day: autouse)

PLUG = "sensor.washer_power"
PLUG_2 = "sensor.dryer_power"


async def _add(hass: HomeAssistant, entry: Any, name: str, kind: str, **details: Any) -> None:
    from custom_components.zephyr.core.appliances import parts_from_window

    if "window_until" in details:
        # Since 0.8.110 the form asks for parts of the day instead of from–until.
        details["parts"] = parts_from_window(details.pop("window_from", None), details.pop("window_until"))
    result = await hass.config_entries.subentries.async_init((entry.entry_id, "appliance"), context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"name": name, "kind": kind})
    assert result["step_id"] == "details"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], details)
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()


async def test_plan_a_wash_with_the_button(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", window_from="08:00:00", window_until="20:00:00")
    await _add(hass, entry, "Droger", "dryer_condenser", window_from="08:00:00", window_until="20:00:00")
    await _tick(hass, freezer, 5)
    assert hass.states.get("button.zephyr_wasmachine_plan") is not None
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "0"

    await hass.services.async_call("button", "press", {"entity_id": "button.zephyr_wasmachine_plan"}, blocking=True)
    await hass.services.async_call("button", "press", {"entity_id": "button.zephyr_wasmachine_plan"}, blocking=True)
    await hass.services.async_call("zephyr", "plan_appliance", {"appliance": "droger"}, blocking=True)
    await _tick(hass, freezer, 70)
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "2"
    best = hass.states.get("sensor.zephyr_wasmachine_best_start")
    assert best is not None and best.state not in ("unknown", "unavailable")
    start = dt_util.parse_datetime(best.state)
    assert start is not None and dt_util.as_local(start).hour < 20
    dryer = dt_util.parse_datetime(hass.states.get("sensor.zephyr_droger_best_start").state)
    washes = sorted(dt_util.parse_datetime(s) for s in best.attributes["starts"])
    assert dryer is not None and dryer >= washes[-1] + timedelta(minutes=120)  # after the last wash
    planner = entry.runtime_data.planner
    assert sum(s.appliance_kwh for s in planner.outcome.slots) > 2.0  # 2 washes + a dryer in the plan

    diag = await async_get_config_entry_diagnostics(hass, entry)
    names = {a["name"] for a in diag["appliances"]["appliances"]}
    assert names == {"Wasmachine", "Droger"} and len(diag["appliances"]["planned"]) == 3

    await hass.services.async_call("button", "press", {"entity_id": "button.zephyr_wasmachine_clear"}, blocking=True)
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "0"


async def test_a_run_on_the_plug_is_learned_and_fulfils_the_plan(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    _set_prices(hass)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", power_entity=PLUG, window_from="08:00:00", window_until="20:00:00")
    await hass.services.async_call("button", "press", {"entity_id": "button.zephyr_wasmachine_plan"}, blocking=True)
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "1"
    # A 40-minute run on the plug.
    for watts, minutes in ((2000, 15), (150, 25), (0, 10)):
        hass.states.async_set(PLUG, str(watts), {"unit_of_measurement": "W", "device_class": "power"})
        await hass.async_block_till_done()
        if watts:
            assert hass.states.get("binary_sensor.zephyr_wasmachine_running").state == "on"
        await _tick(hass, freezer, minutes * 60)
    manager = entry.runtime_data.appliances
    washer = next(iter(manager.appliances.values()))
    assert len(washer.runs) == 1 and washer.runs[0].minutes == 40
    diag = manager.diagnostics()["appliances"][0]
    assert diag["runs"][0]["counted"] is True and diag["runs"][0]["peak_w"] == 2000 and diag["base_load"] is False
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "0"  # the planned run took place
    assert hass.states.get("binary_sensor.zephyr_wasmachine_running").state == "off"


async def test_profile_learned_from_the_recorder_at_once(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Three washes in the plug's history: the learned profile replaces the default at start."""
    from types import SimpleNamespace
    from unittest.mock import patch

    from homeassistant.core import State

    day = dt_util.now() - timedelta(days=3)
    states = []
    for d in range(3):
        start = day + timedelta(days=d)
        for minutes, watts in ((0, 2200), (10, 300), (70, 0)):  # 70 minutes, ~0.65 kWh
            states.append(State(PLUG, str(watts), last_changed=start + timedelta(minutes=minutes)))

    class Recorder:
        async def async_add_executor_job(self, fn: Any, *args: Any) -> Any:
            return fn(*args)

    asked: list[tuple[list[str], dict[str, Any]]] = []

    def history(_hass: Any, _start: Any, _end: Any, entities: list[str], **kwargs: Any) -> dict[str, list[State]]:
        asked.append((list(entities), kwargs))
        return {PLUG: states} if PLUG in entities else {}

    _set_prices(hass)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
    hass.states.async_set(PLUG_2, "0", {"unit_of_measurement": "W", "device_class": "power"})
    with (
        patch("homeassistant.helpers.recorder.get_instance", return_value=Recorder()),
        patch("homeassistant.components.recorder.history.get_significant_states", history),
    ):
        entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
        await _add(hass, entry, "Wasmachine", "washer", power_entity=PLUG)
        await hass.async_block_till_done()
        # OPDRACHT-snelle-opstart §3: one job, without attributes, every state.
        assert asked == [([PLUG], {"significant_changes_only": False, "minimal_response": True, "no_attributes": True})]
        washer = next(iter(entry.runtime_data.appliances.appliances.values()))
        assert len(washer.runs) == 3 and washer.profile_source == "learned"
        assert len(washer.profile()) == 70
        base = washer.base_w

        # A reload reads no history again: the plug was scanned, its base power kept.
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert len(asked) == 1
        washer = next(iter(entry.runtime_data.appliances.appliances.values()))
        assert washer.base_w == base and len(washer.runs) == 3

        # A new plug: only that plug's history.
        await _add(hass, entry, "Droger", "dryer_condenser", power_entity=PLUG_2)
        await hass.async_block_till_done()
        assert [e for e, _ in asked] == [[PLUG], [PLUG_2]]
    assert SimpleNamespace(**hass.states.get("sensor.zephyr_wasmachine_planned").attributes).profile == "learned"


async def test_panel_plans_and_clears_runs_over_the_websocket(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """SPEC-ui-planner §4.1: list, plan, remove one run, clear; the subscription carries a revision."""
    client = await hass_ws_client(hass)
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", window_from="08:00:00", window_until="20:00:00")
    await _add(hass, entry, "Droger", "dryer_condenser", window_from="08:00:00", window_until="20:00:00")
    await _tick(hass, freezer, 5)

    await client.send_json_auto_id({"type": "zephyr/appliances"})
    msg = await client.receive_json()
    assert msg["success"] is True
    view = msg["result"]
    assert {a["name"] for a in view["appliances"]} == {"Wasmachine", "Droger"} and view["planned"] == []
    washer = next(a for a in view["appliances"] if a["name"] == "Wasmachine")
    assert washer["profile"] == "default" and "profile_w" not in washer and washer["plug"] is False
    assert washer["parts"] == ["morning", "afternoon", "evening"] and washer["kwh"] > 0
    assert washer["runs"] == [] and washer["base_w"] == 0.0  # OPDRACHT-apparaten-relais-naar-paneel §1
    revision = view["revision"]

    await client.send_json_auto_id({"type": "zephyr/appliances/plan", "appliance": washer["id"], "runs": 2})
    msg = await client.receive_json()
    assert msg["success"] is True and len(msg["result"]["planned"]) == 2
    await client.send_json_auto_id({"type": "zephyr/appliances/plan", "appliance": "droger"})
    msg = await client.receive_json()
    assert msg["result"]["planned"][-1]["after"] == "Wasmachine"
    assert msg["result"]["revision"] > revision
    await _tick(hass, freezer, 70)

    await client.send_json_auto_id({"type": "zephyr/appliances"})
    planned = (await client.receive_json())["result"]["planned"]
    assert all(p["best_start"] is not None and "saving" in p for p in planned)

    await client.send_json_auto_id({"type": "zephyr/appliances/clear", "index": 0})
    msg = await client.receive_json()
    assert len(msg["result"]["planned"]) == 2
    await client.send_json_auto_id({"type": "zephyr/appliances/clear", "index": 9})
    assert (await client.receive_json())["success"] is False
    await client.send_json_auto_id({"type": "zephyr/appliances/clear", "appliance": "Droger"})
    assert len((await client.receive_json())["result"]["planned"]) == 1
    await client.send_json_auto_id({"type": "zephyr/appliances/clear"})
    assert (await client.receive_json())["result"]["planned"] == []
    await client.send_json_auto_id({"type": "zephyr/appliances/plan", "appliance": "Vaatwasser"})
    assert (await client.receive_json())["success"] is False

    from custom_components.zephyr.websocket_api import now_snapshot

    assert now_snapshot(hass, entry)["appliances_revision"] == entry.runtime_data.appliances.revision


async def test_stroom_shows_the_plugs_with_floor_and_energy_today(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """Screen Stroom: power now and kWh today per plug; the floor is set in the panel."""
    from custom_components.zephyr.websocket_api import settings_view, stroom_view

    client = await hass_ws_client(hass)
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
    await _add(hass, entry, "Wasmachine", "washer", power_entity=PLUG, window_from="08:00:00", window_until="20:00:00")
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    washer = next(d for d in stroom_view(entry)["devices"] if d["name"] == "Wasmachine")
    assert washer["floor"] == "attic" and washer["shown"] is True
    label = stroom_view(entry)["battery_label"]
    assert label and label.startswith("SolarFlow")  # product + packs, never a serial

    await client.send_json_auto_id({"type": "zephyr/house/layout", "floors": {washer["id"]: "first"}, "hidden": []})
    assert (await client.receive_json())["success"]
    assert next(d for d in settings_view(hass, entry)["house"] if d["id"] == washer["id"])["floor"] == "first"

    hass.states.async_set(PLUG, "2", {"unit_of_measurement": "kW", "device_class": "power"})
    await hass.async_block_till_done()
    await _tick(hass, freezer, 30 * 60, step=60)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
    await hass.async_block_till_done()
    washer = next(d for d in stroom_view(entry)["devices"] if d["name"] == "Wasmachine")
    assert washer["power_w"] == 0
    assert 0.95 < washer["today_kwh"] < 1.05  # 2 kW for half an hour


async def test_dryer_goes_along_with_the_washing_and_settings_from_the_panel(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """A dryer set to 'after the washing' is planned once with the washer and cleared with it."""
    client = await hass_ws_client(hass)
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", window_from="10:00:00", window_until="15:00:00")
    await _add(hass, entry, "Droger", "dryer_heat_pump", window_from="12:00:00", window_until="20:00:00", after_washer=True)
    manager = hass.config_entries.async_get_entry(entry.entry_id).runtime_data.appliances

    await client.send_json_auto_id({"type": "zephyr/appliances/plan", "appliance": "Wasmachine", "runs": 2})
    view = (await client.receive_json())["result"]
    kinds = [next(a["kind"] for a in view["appliances"] if a["id"] == p["appliance"]) for p in view["planned"]]
    assert sorted(kinds) == ["dryer_heat_pump", "washer", "washer"]  # one dryer, after the last wash
    dryer_run = next(p for p in view["planned"] if p["after"])
    assert dryer_run["after"] == "Wasmachine"
    assert next(a for a in view["appliances"] if a["name"] == "Droger")["after_washer"] is True

    await client.send_json_auto_id({"type": "zephyr/appliances/clear", "appliance": "Wasmachine"})
    assert (await client.receive_json())["result"]["planned"] == []  # the dryer went with it
    assert manager.planned == []

    dryer_id = next(a.id for a in manager.appliances.values() if a.name == "Droger")
    await client.send_json_auto_id(
        {"type": "zephyr/appliances/update", "appliances": [{"id": dryer_id, "window_from": "15:00", "after_washer": False}]}
    )
    result = (await client.receive_json())["result"]
    assert result == {"changed": 1, "reload": True}
    await hass.async_block_till_done()
    data = hass.config_entries.async_get_entry(entry.entry_id).subentries[dryer_id].data
    assert data["window_from"] == "15:00:00" and data["after_washer"] is False

    # 29-11: parts of the day from the panel replace the window from–until.
    await client.send_json_auto_id({"type": "zephyr/appliances/update", "appliances": [{"id": dryer_id, "parts": ["night", "evening"]}]})
    assert (await client.receive_json())["result"]["changed"] == 1
    await hass.async_block_till_done()
    data = hass.config_entries.async_get_entry(entry.entry_id).subentries[dryer_id].data
    assert data["parts"] == ["evening", "night"] and "window_from" not in data and "window_until" not in data


async def test_plug_use_is_left_out_of_the_house_profile(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """B36 / PLANNING 2.1: planned runs come on top, so the plug's use is not in the house profile."""
    import pytest

    _set_prices(hass)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
    entry = await _setup(hass, fake_sets, freezer, (11, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", power_entity=PLUG, window_from="08:00:00", window_until="20:00:00")
    await _tick(hass, freezer, 5)
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    planner = entry.runtime_data.planner
    assert planner.diagnostics()["appliance_plugs"] == [PLUG]

    start = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    freezer.move_to(start)
    entry.runtime_data.appliances.take_energy()  # what the plug used before this hour
    hass.states.async_set(PLUG, "1600", {"unit_of_measurement": "W", "device_class": "power"})
    await hass.async_block_till_done()
    for q in range(4):
        freezer.move_to(start + timedelta(minutes=15 * (q + 1)))
        planner.quarter_closed(start + timedelta(minutes=15 * q), {"complete": True, "house_kwh": 0.6}, True)
    assert planner.profile.recent[-1][0] == pytest.approx(0.8)  # 2.4 − 4 × 0.4


async def test_a_run_without_plug_counts_half_on_top_of_the_profile(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """SPEC-geplande-verbruikers §3.2: without a plug its usual runs are already in the house profile."""
    import pytest

    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Vaatwasser", "dishwasher", window_from="09:00:00", window_until="23:00:00")
    await _tick(hass, freezer, 5)
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    manager = entry.runtime_data.appliances
    full = sum(manager.profiles()[next(iter(manager.appliances))]) / 60000
    await hass.services.async_call("button", "press", {"entity_id": "button.zephyr_vaatwasser_plan"}, blocking=True)
    await _tick(hass, freezer, 70)
    planner = entry.runtime_data.planner
    assert sum(s.appliance_kwh for s in planner.outcome.slots) == pytest.approx(full / 2, abs=0.01)
    run = manager.planned[0].details
    assert run["kwh"] == pytest.approx(full, abs=0.01) and run["counted_kwh"] == pytest.approx(full / 2, abs=0.01)


async def test_a_tap_on_the_dishwasher_plug_stays_in_the_house_profile(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """The tester's dishwasher plug also feeds the boiling-water tap: its pulses are house use."""
    import pytest

    _set_prices(hass)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
    entry = await _setup(hass, fake_sets, freezer, (11, 0), price_entity=PRICE)
    await _add(hass, entry, "Vaatwasser", "dishwasher", power_entity=PLUG, window_from="09:00:00", window_until="23:00:00")
    await _tick(hass, freezer, 5)
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    planner = entry.runtime_data.planner
    start = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    freezer.move_to(start)
    entry.runtime_data.appliances.take_energy()
    for q in range(4):
        # One tap pulse per quarter: 2 kW for 8 s.
        freezer.move_to(start + timedelta(minutes=15 * q + 3))
        hass.states.async_set(PLUG, "2000", {"unit_of_measurement": "W", "device_class": "power"})
        await hass.async_block_till_done()
        freezer.tick(timedelta(seconds=8))
        hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power"})
        await hass.async_block_till_done()
        freezer.move_to(start + timedelta(minutes=15 * (q + 1)))
        planner.quarter_closed(start + timedelta(minutes=15 * q), {"complete": True, "house_kwh": 0.3}, True)
    assert planner.profile.recent[-1][0] == pytest.approx(1.2)  # nothing taken off for the tap


async def test_an_always_on_plug_of_kind_other_stays_in_the_house_profile(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """A router or fridge on a plug (kind *other*) is never planned as a run: its use is house use.

    Seen at a tester (OPDRACHT-tweeling-soc-profiel §1.2): nine plugs, among them a router and a
    TV that are always on; their whole use came off the profile, which ended at half the real use.
    """
    import pytest

    _set_prices(hass)
    hass.states.async_set(PLUG, "40", {"unit_of_measurement": "W", "device_class": "power"})
    entry = await _setup(hass, fake_sets, freezer, (11, 0), price_entity=PRICE)
    await _add(hass, entry, "Router", "other", power_entity=PLUG, window_from="00:00:00", window_until="23:59:00")
    await _tick(hass, freezer, 5)
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    planner = entry.runtime_data.planner
    assert planner.diagnostics()["appliance_plugs"] == []
    start = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    freezer.move_to(start)
    entry.runtime_data.appliances.take_energy()
    for q in range(4):
        freezer.move_to(start + timedelta(minutes=15 * (q + 1)))
        planner.quarter_closed(start + timedelta(minutes=15 * q), {"complete": True, "house_kwh": 0.1}, True)
    assert planner.profile.recent[-1][0] == pytest.approx(0.4)  # nothing taken off


async def test_start_now_at_the_planned_time(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """B36 automatic start: at the start of a planned run "start now" and an event, once."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Vaatwasser", "dishwasher", window_from="08:00:00", window_until="20:00:00")
    events: list[Any] = []
    hass.bus.async_listen("zephyr_appliance_start", events.append)
    start_now = "binary_sensor.zephyr_vaatwasser_start_now"
    assert hass.states.get(start_now).state == "off"
    fixed = (dt_util.now() + timedelta(minutes=30)).replace(second=0, microsecond=0)
    await hass.services.async_call("zephyr", "plan_appliance", {"appliance": "vaatwasser", "fixed_start": fixed}, blocking=True)
    await _tick(hass, freezer, 20 * 60, step=60)
    assert hass.states.get(start_now).state == "off" and not events
    await _tick(hass, freezer, 12 * 60, step=60)
    state = hass.states.get(start_now)
    assert state.state == "on"
    assert dt_util.parse_datetime(state.attributes["start"]) == fixed
    assert len(events) == 1 and events[0].data["appliance"] == "Vaatwasser" and events[0].data["kind"] == "dishwasher"
    assert dt_util.parse_datetime(events[0].data["finish"]) > fixed
    # Not again, and off after 30 minutes when nothing ran.
    await _tick(hass, freezer, 31 * 60, step=60)
    assert len(events) == 1
    assert hass.states.get(start_now).state == "off"


def test_the_blueprint_is_valid() -> None:
    from pathlib import Path

    from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
    from homeassistant.components.blueprint.models import Blueprint
    from homeassistant.util.yaml import load_yaml_dict

    path = Path(__file__).parents[2] / "blueprints/automation/zephyr/start_appliance.yaml"
    blueprint = Blueprint(load_yaml_dict(path), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA)
    assert set(blueprint.inputs) == {"start_entity", "ready_entity", "start_actions", "not_ready_actions"}


async def test_a_delayed_start_waiting_on_a_few_watts_is_no_run(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """OPDRACHT-apparaat-uitgestelde-start: set to start in 11 hours on the machine itself, the
    washer draws 6 W. Not running, the planned run stays, *waiting*. The real wash (2 050 W)
    counts at once; a pause of 2 minutes at 3 W is no end of the run."""
    _set_prices(hass)
    attrs = {"unit_of_measurement": "W", "device_class": "power"}
    hass.states.async_set(PLUG, "0", attrs)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", power_entity=PLUG, window_from="08:00:00", window_until="23:00:00")
    await hass.services.async_call("button", "press", {"entity_id": "button.zephyr_wasmachine_plan"}, blocking=True)
    manager = entry.runtime_data.appliances
    washer = next(iter(manager.appliances.values()))
    assert washer.threshold == 25.0
    for watts in ("6", "7", "5", "6"):  # the display and the clock, for 11 hours in all
        hass.states.async_set(PLUG, watts, attrs)
        await hass.async_block_till_done()
        await _tick(hass, freezer, 165 * 60)
    assert hass.states.get("binary_sensor.zephyr_wasmachine_running").state == "off"
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "1"
    view = manager.view()["appliances"][0]
    assert view["running"] is False and view["waiting"] is True
    assert washer.runs == []

    hass.states.async_set(PLUG, "2050", attrs)  # the delayed start
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.zephyr_wasmachine_running").state == "on"  # at once: a heating element
    await _tick(hass, freezer, 15 * 60)
    hass.states.async_set(PLUG, "3", attrs)  # a pause in the programme
    await hass.async_block_till_done()
    await _tick(hass, freezer, 2 * 60)
    assert hass.states.get("binary_sensor.zephyr_wasmachine_running").state == "on"
    hass.states.async_set(PLUG, "180", attrs)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 20 * 60)
    hass.states.async_set(PLUG, "6", attrs)  # done, the display stays on
    await hass.async_block_till_done()
    await _tick(hass, freezer, 10 * 60)
    assert hass.states.get("binary_sensor.zephyr_wasmachine_running").state == "off"
    assert len(washer.runs) == 1 and 36 <= washer.runs[0].minutes <= 38  # the wash only, not the 11 hours before
    assert hass.states.get("sensor.zephyr_wasmachine_planned").state == "0"


async def test_a_small_motor_counts_as_running_after_a_minute(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """Below the heating element: running once it stays above the threshold for 60 s."""
    attrs = {"unit_of_measurement": "W", "device_class": "power"}
    hass.states.async_set(PLUG, "0", attrs)
    entry = await _setup(hass, fake_sets, freezer, (9, 0))
    await _add(hass, entry, "Droger", "dryer_heat_pump", power_entity=PLUG, window_from="08:00:00", window_until="20:00:00")
    hass.states.async_set(PLUG, "400", attrs)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.zephyr_droger_running").state == "off"
    await _tick(hass, freezer, 70)
    assert hass.states.get("binary_sensor.zephyr_droger_running").state == "on"
    assert entry.runtime_data.appliances is not None


async def test_the_contract_lists_appliances_plans_and_previews(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """OPDRACHT-zephyr-api-appliances / -appliance-plan: get_appliances, the chosen start and
    costs in the answer and in get_plan, a preview that stores nothing, and an event when a
    run goes away."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Vaatwasser", "dishwasher", window_from="08:00:00", window_until="20:00:00")
    await _tick(hass, freezer, 5)
    api = await hass.services.async_call("zephyr", "get_api", {}, blocking=True, return_response=True)
    assert {"list_appliances", "appliance_plan", "appliance_preview"} <= set(api["features"])
    listed = await hass.services.async_call("zephyr", "get_appliances", {}, blocking=True, return_response=True)
    [item] = listed["appliances"]
    manager = entry.runtime_data.appliances
    appliance_id = next(iter(manager.appliances))
    assert item["appliance_id"] == appliance_id and item["name"] == "Vaatwasser" and item["kind"] == "dishwasher"
    assert item["profile"]["source"] == "default" and item["profile"]["minutes"] > 0 and item["profile"]["kwh"] > 0

    events: list[Any] = []
    hass.bus.async_listen("zephyr_appliance_plan_changed", events.append)
    preview = await hass.services.async_call(
        "zephyr", "plan_appliance", {"appliance": appliance_id, "preview": True}, blocking=True, return_response=True
    )
    [run] = preview["planned"]
    assert preview["preview"] is True and run["best_start"] is not None and run["cost"] is not None
    assert run["cost_now"] >= run["cost"] - 1e-9 and run["minutes"] == item["profile"]["minutes"]
    assert 0 <= run["solar_share"] <= 1
    assert manager.planned == [] and not events  # nothing stored

    planned = await hass.services.async_call("zephyr", "plan_appliance", {"appliance": "Vaatwasser"}, blocking=True, return_response=True)
    [run] = planned["planned"]
    assert run["appliance"] == appliance_id and run["appliance_id"] == appliance_id and run["name"] == "Vaatwasser"
    assert run["best_start"] is not None and run["finish"] is not None and run["index"] == 0
    await hass.async_block_till_done()
    assert len(events) == 1 and events[0].data["planned"][0]["best_start"] == run["best_start"]
    plan = await hass.services.async_call("zephyr", "get_plan", {}, blocking=True, return_response=True)
    assert plan["appliances"]["planned"][0]["best_start"] == run["best_start"]
    # The same plan again: no event; cleared: one with no runs.
    await hass.services.async_call("zephyr", "recalculate", {}, blocking=True)
    await hass.async_block_till_done()
    assert len(events) == 1
    await hass.services.async_call("zephyr", "clear_appliance", {"appliance": "Vaatwasser"}, blocking=True)
    await hass.async_block_till_done()
    assert len(events) == 2 and events[-1].data["planned"] == []


async def test_rename_and_remove_an_appliance(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any
) -> None:
    """OPDRACHT-naam-apparaten-wijzigen: a name from the plug (never the entity id), renamed in the
    panel with its runs kept, errors for an empty/long/taken name, and removed with its plan."""
    from custom_components.zephyr.core.appliances import PlannedRun, Run

    client = await hass_ws_client(hass)
    _set_prices(hass)
    hass.states.async_set(PLUG, "0", {"unit_of_measurement": "W", "device_class": "power", "friendly_name": "Energy Socket Vermogen"})
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    # No name typed: the plug's friendly name; an entity id typed: the same.
    await _add(hass, entry, "", "dishwasher", power_entity=PLUG, window_from="08:00:00", window_until="20:00:00")
    await _add(hass, entry, "sensor.dryer_power", "washer", window_from="08:00:00", window_until="20:00:00")
    await _tick(hass, freezer, 5)
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    manager = entry.runtime_data.appliances
    names = sorted(a.name for a in manager.appliances.values())
    assert names == ["Energy Socket Vermogen", "Wasmachine"] or names == ["Energy Socket Vermogen", "Washing machine"]
    dish = next(a for a in manager.appliances.values() if a.kind == "dishwasher")
    washer = next(a for a in manager.appliances.values() if a.kind == "washer")
    dish.runs = [Run(dt_util.utcnow() - timedelta(days=1), 120, 1.1, (550.0,) * 120)]
    await manager.async_flush()

    for name, code in (("  ", "name_empty"), ("x" * 41, "name_long"), (washer.name.upper(), "name_taken")):
        await client.send_json_auto_id({"type": "zephyr/appliances/update", "appliances": [{"id": dish.id, "name": name}]})
        reply = await client.receive_json()
        assert reply["success"] is False and reply["error"]["code"] == code
    await client.send_json_auto_id(
        {"type": "zephyr/appliances/update", "appliances": [{"id": dish.id, "name": " Vaatwasser ", "parts": ["evening", "night"]}]}
    )
    assert (await client.receive_json())["result"] == {"changed": 1, "reload": True}
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert entry.subentries[dish.id].title == "Vaatwasser"
    manager = entry.runtime_data.appliances
    renamed = manager.appliances[dish.id]
    assert renamed.name == "Vaatwasser" and len(renamed.runs) == 1  # the runs stay with the id

    # Remove: gone after the reload, with its planned run.
    manager.planned.append(PlannedRun(dish.id, dt_util.utcnow(), dt_util.utcnow() + timedelta(hours=6)))
    manager._save()
    await manager.async_flush()
    await client.send_json_auto_id({"type": "zephyr/appliances/remove", "appliance_id": dish.id})
    assert (await client.receive_json())["result"] == {"ok": True}
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert dish.id not in entry.subentries and dish.id not in entry.runtime_data.appliances.appliances
    assert entry.runtime_data.appliances.planned == []
    await client.send_json_auto_id({"type": "zephyr/appliances/remove", "appliance_id": dish.id})
    reply = await client.receive_json()
    assert reply["success"] is False and reply["error"]["code"] == "not_found"


async def test_reconfigure_changes_the_name(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _add(hass, entry, "Wasmachine", "washer", window_from="08:00:00", window_until="20:00:00")
    await _add(hass, entry, "Droger", "dryer_condenser", window_from="08:00:00", window_until="20:00:00")
    subentry = next(s for s in entry.subentries.values() if s.title == "Wasmachine")
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "appliance"), context={"source": config_entries.SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"name": "droger", "parts": ["morning"]})
    assert result["errors"] == {"name": "name_taken"}
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"name": "Was", "parts": ["morning"]})
    assert result["type"] == "abort"
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert entry.subentries[subentry.subentry_id].title == "Was" and entry.subentries[subentry.subentry_id].data["name"] == "Was"
