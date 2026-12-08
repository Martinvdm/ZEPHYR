"""Settings in the panel (SPEC-ui §3.4, UI-6): one list of fields, in step with the options flow."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.settings_schema import BY_KEY, FIELDS, GROUPS, apply_changes, is_modified

from .conftest import FakeSets
from .test_shadow import P1, _install_with_p1


def test_every_field_has_a_known_group_and_a_sane_range() -> None:
    assert len(BY_KEY) == len(FIELDS)
    for field in FIELDS:
        assert field.group in GROUPS
        if field.kind == "number":
            assert field.minimum is not None and field.maximum is not None and field.minimum < field.maximum
            if field.default is not None:
                assert field.minimum <= field.default <= field.maximum, field.key


def test_modified() -> None:
    min_soc = BY_KEY["min_soc"]
    assert not is_modified(min_soc, {})
    assert not is_modified(min_soc, {"min_soc": min_soc.default})
    assert is_modified(min_soc, {"min_soc": 15})
    assert not is_modified(BY_KEY["tariff_fixed_month"], {"tariff_fixed_month": None})
    assert is_modified(BY_KEY["plan_allow_export"], {"plan_allow_export": True})


async def test_same_keys_and_ranges_as_the_options_flow(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    """The panel and HA's options flow must ask the same things within the same limits."""
    entry = await _install_with_p1(hass, fake_sets)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    schema = result["data_schema"].schema
    flow: dict[str, Any] = {str(key): value for key, value in schema.items()}
    assert set(flow) == set(BY_KEY)
    for key, sel in flow.items():
        field = BY_KEY[key]
        if isinstance(sel, selector.NumberSelector):
            config = sel.config
            assert field.kind == "number", key
            assert (config["min"], config["max"]) == (field.minimum, field.maximum), key
            assert config["step"] == field.step, key
            assert config.get("unit_of_measurement") == field.unit, key
        elif sel is bool:
            assert field.kind == "bool", key
        elif isinstance(sel, selector.EntitySelector):
            assert field.kind == ("entities" if sel.config.get("multiple") else "entity"), key
            assert sel.config["domain"] == [field.domain], key
        elif isinstance(sel, selector.SelectSelector):
            assert field.kind == "select", key
            assert bool(sel.config.get("multiple")) == field.multiple, key


async def test_settings_get(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, "min_soc": 15, "plan_buffer": 10})
    await hass.async_block_till_done()

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    msg = await client.receive_json()
    assert msg["success"] is True
    view = msg["result"]
    assert view["can_edit"] is True
    assert [g["key"] for g in view["groups"]] == list(GROUPS)
    fields = {f["key"]: f for g in view["groups"] for f in g["fields"]}
    assert fields["min_soc"]["value"] == 15 and fields["min_soc"]["modified"] is True
    assert fields["max_soc"]["modified"] is False
    assert fields["plan_buffer"]["value"] == 10 and fields["plan_buffer"]["modified"] is True
    battery = next(g for g in view["groups"] if g["key"] == "battery")
    assert battery["modified"] == 1
    assert fields["p1_entity"]["status"]["state"] == "ok"
    assert fields["price_entity"]["status"] == {"state": "unset"}
    assert fields["tariff_supplier"]["choices"][0]["value"] == "own"
    # P4: every margin is editable; empty = the table's value (own tariffs: 0).
    assert fields["tariff_markup_import"]["active"] is True and fields["tariff_markup_import"]["value"] is None
    assert fields["tariff_markup_import"]["in_use"] == 0.0
    assert "tariff_energy_tax" not in fields and "tariff_vat" not in fields
    assert fields["p1_entity"]["reload"] is True and fields["min_soc"]["reload"] is False
    vacation = view["vacation"]
    assert vacation["active"] is False and vacation["until"] is None
    assert vacation["entities"]["switch"].startswith("switch.")
    assert vacation["entities"]["until"].startswith("datetime.")


async def test_settings_get_read_only_for_other_users(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, hass_read_only_access_token: str
) -> None:
    await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    msg = await client.receive_json()
    assert msg["success"] is True
    assert msg["result"]["can_edit"] is False


def test_panel_has_texts_for_every_field() -> None:
    """Label, help and more text in the panel's translations for every field and group."""
    import json
    from pathlib import Path

    root = Path(__file__).parents[2] / "frontend" / "src" / "locales"
    for lang in ("nl", "en"):
        texts = json.loads((root / f"{lang}.json").read_text(encoding="utf-8"))["settings"]
        assert set(texts["fields"]) == set(BY_KEY), lang
        assert set(texts["groups"]) == set(GROUPS), lang
        for key, field in texts["fields"].items():
            assert field["label"] and field["help"] and field["more"], (lang, key)


# --- UI-7: changing settings ----------------------------------------------

BASE = {"p1_entity": P1}


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"min_soc": 60}, ("min_soc", "out_of_range")),
        ({"min_soc": 12.5}, ("min_soc", "off_step")),
        ({"min_soc": "veel"}, ("min_soc", "not_a_number")),
        ({"min_soc": True}, ("min_soc", "not_a_number")),
        ({"min_soc": None}, ("min_soc", "required")),
        ({"plan_allow_export": "ja"}, ("plan_allow_export", "not_a_bool")),
        ({"p1_source": "three"}, ("p1_source", "unknown_choice")),
        ({"excluded_hvac_modes": ["warm"]}, ("excluded_hvac_modes", "unknown_choice")),
        ({"excluded_hvac_modes": ["heat", "boil"]}, ("excluded_hvac_modes", "unknown_choice")),
        ({"tariff_supplier": "nobody"}, ("tariff_supplier", "unknown_choice")),
        ({"p1_entity": "switch.p1"}, ("p1_entity", "not_an_entity")),
        ({"p1_entity": "sensor.gone"}, ("p1_entity", "entity_missing")),
        ({"excluded_climate_entity": "sensor.living"}, ("excluded_climate_entity", "not_an_entity")),
        ({"nonsense": 1}, ("nonsense", "unknown_key")),
        ({"p1_entity": None}, ("base", "p1_missing")),
        ({"p1_source": "import_export", "p1_import_entity": "sensor.in"}, ("base", "p1_pair_incomplete")),
        ({"p1_source": "import_export", "p1_import_entity": "sensor.in", "p1_export_entity": "sensor.in"}, ("base", "p1_pair_same")),
    ],
)
def test_apply_changes_rejects(changes: dict[str, Any], error: tuple[str, str]) -> None:
    result = apply_changes(BASE, changes, entity_ok=lambda e: e != "sensor.gone")
    assert result.errors == {error[0]: error[1]}
    assert result.options == BASE and result.changed == ()


def test_apply_changes_stores_like_the_options_flow() -> None:
    result = apply_changes(
        {**BASE, "tariff_fixed_month": 0.1, "plan_buffer": 10},
        {"min_soc": "15", "plan_wear_cost": 0.021, "tariff_fixed_month": None, "excluded_hvac_modes": ["cool", "heat", "heat"]},
        reset=["plan_buffer"],
    )
    assert result.errors == {}
    assert result.options == {**BASE, "min_soc": 15.0, "plan_wear_cost": 0.021, "excluded_hvac_modes": ["heat", "cool"]}
    assert set(result.changed) == {"min_soc", "plan_wear_cost", "tariff_fixed_month", "plan_buffer", "excluded_hvac_modes"}
    assert result.reload is True  # the air-conditioner modes are a source setting
    assert apply_changes(BASE, {"min_soc": 15}).reload is False
    assert apply_changes(BASE, {"p1_entity": P1}).changed == ()


def _example(hass: HomeAssistant, key: str, suppliers: list[str]) -> dict[str, Any]:
    """A valid value for every field that differs from what is set (plus what it needs)."""
    field = BY_KEY[key]
    energy = {"device_class": "energy", "unit_of_measurement": "kWh"}
    hass.states.async_set("sensor.p1_in", "1", {"device_class": "power"})
    hass.states.async_set("sensor.p1_out", "0", {"device_class": "power"})
    hass.states.async_set("sensor.counter", "12.5", energy)
    hass.states.async_set("climate.living", "heat", {"hvac_action": "heating"})
    if field.kind == "number":
        assert field.minimum is not None and field.maximum is not None
        return {key: field.maximum if field.default in (None, field.minimum) else field.minimum}
    if field.kind == "bool":
        return {key: not field.default}
    if field.kind == "select":
        if field.multiple:
            return {key: ["cool"]}
        if key == "tariff_supplier":
            return {key: suppliers[1]}
        if key == "preferred_set":
            return {key: "1"}
        return {key: next(o for o in field.options if o != field.default)} | (
            {"p1_import_entity": "sensor.p1_in", "p1_export_entity": "sensor.p1_out"} if key == "p1_source" else {}
        )
    if field.domain == "binary_sensor":
        hass.states.async_set("binary_sensor.workday_sensor", "on")
        return {key: "binary_sensor.workday_sensor"}
    if field.domain == "number":
        hass.states.async_set("number.inverter_limit", "100")
        return {key: "number.inverter_limit"}
    if field.domain == "switch":
        hass.states.async_set("switch.export_limit", "off")
        return {key: "switch.export_limit"}
    if key == "excluded_climate_entity":
        return {key: "climate.living", "excluded_energy_entity": "sensor.counter"}
    if field.kind == "entities":
        return {key: ["sensor.p1_in" if field.device_class == "power" else "sensor.counter"]}
    return {key: "sensor.p1_in" if field.device_class == "power" else "sensor.counter"}


@pytest.mark.parametrize("key", list(BY_KEY))
async def test_settings_set_every_key(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, key: str) -> None:
    """Live fields change without a reload; sources reload ZEPHYR (SPEC-ui §3.4)."""
    if key == "tariff_grid_area":
        pytest.skip("the shipped table has no Belgian grid areas yet; see test_country_region_and_grid_area")
    entry = await _install_with_p1(hass, fake_sets)
    runtime = entry.runtime_data
    assert runtime.tariffs is not None and runtime.tariffs.table is not None
    suppliers = ["own", *(k for k, _n in runtime.tariffs.table.choices())]
    changes = _example(hass, key, suppliers)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": changes})
    msg = await client.receive_json()
    assert msg["success"] is True, msg
    assert msg["result"]["ok"] is True, msg["result"]
    assert key in msg["result"]["changed"]
    assert msg["result"]["reload"] is BY_KEY[key].reload
    await hass.async_block_till_done()
    for k, v in changes.items():
        assert entry.options[k] == v, k
    if BY_KEY[key].reload:
        assert entry.runtime_data is not runtime
    else:
        assert entry.runtime_data is runtime
        assert runtime.options == dict(entry.options)


async def test_live_settings_reach_engine_planner_and_tariffs(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    runtime = entry.runtime_data
    control, tariffs = runtime.control, runtime.tariffs
    assert control is not None and tariffs is not None
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "zephyr/settings/set",
            "changes": {
                "min_soc": 20,
                "max_soc": 90,
                "tariff_fixed_month": 12.5,
                "tariff_markup_import": 0.02,
                "swap_kwh": 1.0,
                "equal_power": True,
            },
        }
    )
    assert (await client.receive_json())["result"]["ok"] is True
    await hass.async_block_till_done()
    assert (control.engine.settings.min_soc, control.engine.settings.max_soc) == (20, 90)
    # The distributor's options are live too (they waited for a restart before).
    assert (control.engine.distributor.swap_kwh, control.engine.distributor.equal_power) == (1.0, True)
    assert tariffs.fixed_month == 12.5
    assert tariffs.tariffs_for(dt_util.now().date()).markup_import == 0.02
    await client.send_json_auto_id({"type": "zephyr/settings/set", "reset": ["min_soc", "tariff_fixed_month"]})
    assert (await client.receive_json())["result"]["changed"] == ["min_soc", "tariff_fixed_month"]
    await hass.async_block_till_done()
    assert control.engine.settings.min_soc == BY_KEY["min_soc"].default
    assert tariffs.fixed_month == 0.0
    assert entry.runtime_data is runtime


async def test_settings_set_reports_errors_and_changes_nothing(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    before = dict(entry.options)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"min_soc": 70, "max_soc": 95}})
    msg = await client.receive_json()
    assert msg["result"] == {"ok": False, "errors": {"min_soc": "out_of_range"}}
    assert dict(entry.options) == before


async def test_settings_set_only_for_administrators(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, hass_read_only_access_token: str
) -> None:
    await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"min_soc": 15}})
    msg = await client.receive_json()
    assert msg["success"] is False and msg["error"]["code"] == "unauthorized"


async def test_air_conditioner_status_next_to_the_fields(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    hass.states.async_set("sensor.counter", "12.5", {"device_class": "energy", "unit_of_measurement": "kWh"})
    hass.states.async_set("climate.living", "heat", {"hvac_action": "heating"})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": "zephyr/settings/set",
            "changes": {"excluded_energy_entity": "sensor.counter", "excluded_climate_entity": "climate.living"},
        }
    )
    assert (await client.receive_json())["result"]["reload"] is True
    await hass.async_block_till_done()
    assert entry.runtime_data.control is not None and entry.runtime_data.control.excluded is not None
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    fields = {f["key"]: f for g in (await client.receive_json())["result"]["groups"] for f in g["fields"]}
    assert fields["excluded_climate_entity"]["status"] == {"state": "ok", "mode": "heat", "action": "heating"}
    assert fields["excluded_energy_entity"]["status"] == {"state": "ok", "no_step": True}
    assert fields["excluded_hvac_modes"]["multiple"] is True
    hass.states.async_set("climate.living", "unavailable")
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    fields = {f["key"]: f for g in (await client.receive_json())["result"]["groups"] for f in g["fields"]}
    assert fields["excluded_climate_entity"]["status"] == {"state": "unavailable"}


async def test_options_flow_needs_the_counter_for_a_climate_entity(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    hass.states.async_set("climate.living", "heat")
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_entity": P1, "excluded_climate_entity": "climate.living"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "excluded_needs_counter"}


def test_show_if_points_at_real_fields_and_choices() -> None:
    """Every condition names an existing field and one of its choices ("*" = an entity filled in)."""
    from custom_components.zephyr.settings_schema import BY_KEY, FIELDS

    conditional = [f for f in FIELDS if f.show_if]
    assert {f.key for f in conditional} >= {
        "p1_entity",
        "p1_import_entity",
        "p1_export_entity",
        "curtail_switch_off",
        "curtail_in_shadow",
        "excluded_climate_entity",
        "excluded_hvac_modes",
    }
    for field in conditional:
        key, values = field.show_if  # type: ignore[misc]
        other = BY_KEY[key]
        assert other.show_if is None, field.key  # no chains
        for value in values:
            if key == "tariff_supplier":
                assert value in ("own", "fixed"), field.key  # the suppliers come from the table; these two are ZEPHYR's own
                continue
            assert value in other.options if value != "*" else other.kind in ("entity", "entities"), field.key
        assert field.as_dict()["show_if"] == {"key": key, "values": list(values)}


def test_climate_without_counter_is_kept_not_refused() -> None:
    """Hidden in the panel and not used by control.py; the options flow still asks for the counter."""
    result = apply_changes(BASE, {"excluded_climate_entity": "climate.living"}, entity_ok=lambda e: True)
    assert result.errors == {}


def test_sections_are_complete_and_translated() -> None:
    """Subtabs (0.8.85): a group with sections has every field in one; each section has a name in the panel."""
    import json
    from pathlib import Path

    from custom_components.zephyr.settings_schema import FIELDS, GROUPS

    root = Path(__file__).parents[2] / "frontend" / "src" / "locales"
    names = {lang: json.loads((root / f"{lang}.json").read_text())["settings"]["sections"] for lang in ("nl", "en")}
    for group in GROUPS:
        fields = [f for f in FIELDS if f.group == group]
        sectioned = [f for f in fields if f.section]
        assert not sectioned or len(sectioned) == len(fields), group
        for f in sectioned:
            assert f.section in names["nl"] and f.section in names["en"], f.key
    assert {f.section for f in FIELDS if f.group == "sources"} == {"meter", "prices", "solar", "counters"}
    assert next(f for f in FIELDS if f.key == "calibration_days").group == "battery"


def test_the_old_inverter_fields_are_gone() -> None:
    # OPDRACHT-afknijpen-meerdere-omvormers: the inverters are a list now (zephyr/curtail/inverters/update).
    result = apply_changes({**BASE, "curtail_mode": "curtail_zephyr"}, {"curtail_switch_off": True})
    assert result.errors == {} and result.options["curtail_switch_off"] is True and result.reload is True


def test_charge_start_cost_is_a_live_planner_setting() -> None:
    # OPDRACHT-laadstart-kost: was fixed at €0.02 in the planner; now a setting, without a reload.
    from custom_components.zephyr.planner_runner import planner_settings

    result = apply_changes(BASE, {"plan_charge_start_cost": 0.05})
    assert result.errors == {} and result.reload is False
    assert planner_settings(result.options).charge_start_cost == 0.05
    assert planner_settings(BASE).charge_start_cost == 0.02


async def test_grid_target_entities_write_the_options_without_a_reload(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    """OPDRACHT-doel-net-instelbaar §2: number entities, one value with panel and Configureren; live."""
    from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

    entry = await _install_with_p1(hass, fake_sets)
    runtime = entry.runtime_data
    control = runtime.control
    assert control is not None
    state = hass.states.get("number.zephyr_target_grid_deliver")
    assert state is not None and float(state.state) == 5.0
    await hass.services.async_call("number", "set_value", {"entity_id": "number.zephyr_target_grid_deliver", "value": 25}, blocking=True)
    await hass.services.async_call("number", "set_value", {"entity_id": "number.zephyr_target_grid_charge", "value": 25}, blocking=True)
    await hass.async_block_till_done()
    assert entry.runtime_data is runtime  # no reload
    assert entry.options["target_grid_deliver"] == 25.0
    assert (control.engine.settings.target_grid_deliver, control.engine.settings.target_grid_charge) == (25.0, 25.0)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["control"]["targets"] == {"deliver": 25.0, "charge": 25.0, "default": False, "crossed": False}
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    view = (await client.receive_json())["result"]
    fields = {f["key"]: f for g in view["groups"] for f in g["fields"]}
    assert fields["target_grid_deliver"]["value"] == 25.0 and fields["target_grid_deliver"]["reload"] is False
    status = fields["p1_entity"]["status"]
    assert status["slow_after_s"] == 2.5 and "slow" in status


async def test_max_power_total_auto_value_and_entity(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-max-vermogen-en-netgrens A / ui-setgrenzen: the automatic total and its parts; the entity sets it live."""
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    msg = await client.receive_json()
    fields = {f["key"]: f for g in msg["result"]["groups"] for f in g["fields"]}
    assert fields["max_charge_power"]["auto_parts"] == [2400] and fields["max_charge_power"]["auto_value"] == 2400
    assert fields["max_charge_power"]["value"] is None
    from homeassistant.helpers import entity_registry as er

    entity_id = er.async_get(hass).async_get_entity_id("number", "zephyr", f"{entry.entry_id}_max_charge_power")
    assert entity_id is not None, [s.entity_id for s in hass.states.async_all("number")]
    await hass.services.async_call("number", "set_value", {"entity_id": entity_id, "value": 1500}, blocking=True)
    await hass.async_block_till_done()
    assert entry.options["max_charge_power"] == 1500
    assert entry.runtime_data.control.engine.settings.max_charge_power == 1500
    assert entry.runtime_data.control.power_limits_kw()[0] == 1.5
    await hass.services.async_call("number", "set_value", {"entity_id": entity_id, "value": 0}, blocking=True)
    await hass.async_block_till_done()
    assert "max_charge_power" not in entry.options
    assert entry.runtime_data.control.engine.settings.max_charge_power is None


async def test_solar_thresholds_are_live_settings(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-zonneladen-instelbaar: the four thresholds reach the controller without a reload; minutes → seconds."""
    entry = await _install_with_p1(hass, fake_sets)
    runtime = entry.runtime_data
    settings = runtime.control.engine.settings
    assert (settings.solar_start_power, settings.solar_start_window, settings.solar_stop_delay, settings.solar_min_on) == (250, 30, 30, 300)
    client = await hass_ws_client(hass)
    changes = {"solar_start_power": 0, "solar_start_window": 60, "solar_stop_delay": 0, "solar_min_on": 10}
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": changes})
    msg = await client.receive_json()
    assert msg["result"]["ok"] is True and msg["result"]["reload"] is False
    await hass.async_block_till_done()
    assert entry.runtime_data is runtime
    settings = runtime.control.engine.settings
    assert (settings.solar_start_power, settings.solar_start_window, settings.solar_stop_delay, settings.solar_min_on) == (0, 60, 0, 600)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    view = (await client.receive_json())["result"]
    assert view["min_power"] == 100
    # Before 1-1-2027 the panel still shows the markup within saldering; after it, None (hidden).
    assert view["saldering_until"] == ("2027-01-01" if dt_util.now().date() < date(2027, 1, 1) else None)
    sources = next(g for g in view["groups"] if g["key"] == "sources")
    assert [f["section"] for f in sources["fields"] if f["key"] in changes] == ["solar"] * 4


async def test_grid_guard_settings_and_phase_readings(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-max-vermogen-en-netgrens B: fuse and margin live; the current sensor reaches the guard."""
    entry = await _install_with_p1(hass, fake_sets)
    hass.states.async_set("sensor.p1_current", "12.5", {"device_class": "current", "unit_of_measurement": "A"})
    hass.states.async_set("sensor.p1_voltage", "238", {"device_class": "voltage", "unit_of_measurement": "V"})
    client = await hass_ws_client(hass)
    changes = {"main_fuse": 35, "fuse_margin": 90, "group_fuse": 16, "p1_l1_current_entity": "sensor.p1_current"}
    changes |= {"p1_l1_voltage_entity": "sensor.p1_voltage"}
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": changes})
    msg = await client.receive_json()
    assert msg["result"]["ok"] is True, msg
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    settings = control.engine.settings
    assert (settings.main_fuse, settings.fuse_margin, settings.group_fuse) == (35, 90, 16)
    assert control.engine.grid_guard.limit_a == 31.5
    phases = control._phases()
    assert len(phases) == 1 and phases[0].current == 12.5 and phases[0].voltage == 238.0
    from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

    diag = await async_get_config_entry_diagnostics(hass, entry)
    guard = diag["control"]["grid_guard"]
    assert guard["limit_a"] == 31.5 and guard["current_sensors"] == 1 and guard["cap_w"] is None


async def test_main_fuse_follows_the_connection(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """Empty = 1 × 35 A on one phase, 3 × 25 A on three (1-12); filled in wins."""
    from custom_components.zephyr.control import main_fuse

    assert main_fuse({}) == 35 and main_fuse({"grid_phases": "3"}) == 25 and main_fuse({"grid_phases": "3", "main_fuse": 40}) == 40
    entry = await _install_with_p1(hass, fake_sets)
    assert entry.runtime_data.control.engine.settings.main_fuse == 35
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    fields = {f["key"]: f for g in (await client.receive_json())["result"]["groups"] for f in g["fields"]}
    assert fields["main_fuse"]["value"] is None and fields["main_fuse"]["auto_value"] == 35
    assert "group_fuse" not in fields  # one set: no circuit of the sets


async def test_country_region_and_grid_area(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-tarieven-land-netgebied."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parents[1] / "core"))
    from test_tariff_country import belgian_table

    from custom_components.zephyr.core.tariff_table import TariffTable

    hass.config.country = "DE"
    entry = await _install_with_p1(hass, fake_sets)
    entry.runtime_data.tariffs.table = TariffTable(belgian_table())
    client = await hass_ws_client(hass)

    async def view() -> dict[str, Any]:
        await client.send_json_auto_id({"type": "zephyr/settings/get"})
        return (await client.receive_json())["result"]

    async def put(changes: dict[str, Any]) -> dict[str, Any]:
        await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": changes})
        result = (await client.receive_json())["result"]
        await hass.async_block_till_done()
        return result

    got = await view()
    assert got["tariff_country"] == "NL"  # DE is neither NL nor BE
    fields = {f["key"]: f for g in got["groups"] for f in g["fields"]}
    choices = {c["value"]: c for c in fields["tariff_supplier"]["choices"]}
    assert choices["be_dynamic"]["country"] == "BE" and choices["frank_energie"]["country"] == "NL"
    assert "country" not in choices["own"] and "country" not in choices["fixed"]
    assert got["capacity_tariff"] is None and [a["value"] for a in got["grid_areas"]["WAL"]] == ["ores_namur"]

    # A Belgian supplier while the country is NL: refused.
    result = await put({"tariff_supplier": "be_dynamic"})
    assert result["errors"] == {"tariff_supplier": "wrong_country"}
    # Belgium, Wallonia, but a Flemish grid area: refused.
    result = await put({"tariff_country": "BE", "tariff_region": "WAL", "tariff_grid_area": "fluvius_halle_vilvoorde"})
    assert result["errors"] == {"tariff_grid_area": "wrong_region"}
    result = await put(
        {"tariff_country": "BE", "tariff_region": "VL", "tariff_grid_area": "fluvius_halle_vilvoorde", "tariff_supplier": "be_dynamic"}
    )
    assert result["ok"] is True
    entry.runtime_data.tariffs.table = TariffTable(belgian_table())  # the reload read the shipped table again
    got = await view()
    assert got["tariff_country"] == "BE"
    assert got["capacity_tariff"]["eur_per_kw_year"] == 59.1 and got["capacity_tariff"]["min_kw"] == 2.5


async def test_country_follows_the_supplier_or_home_assistant(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    hass.config.country = "BE"
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    assert (await client.receive_json())["result"]["tariff_country"] == "BE"
    hass.config_entries.async_update_entry(entry, options={**entry.options, "tariff_supplier": "frank_energie"})
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    assert (await client.receive_json())["result"]["tariff_country"] == "NL"  # an existing installation keeps NL


async def test_peak_shaving_only_in_flanders(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-capaciteitstarief: on only with Belgian tariffs in Flanders; the meter's month peak counts."""
    hass.config.country = "NL"
    entry = await _install_with_p1(hass, fake_sets)
    control = entry.runtime_data.control
    assert control is not None
    client = await hass_ws_client(hass)

    async def put(changes: dict[str, Any]) -> None:
        await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": changes})
        assert (await client.receive_json())["result"]["ok"] is True
        await hass.async_block_till_done()

    await put({"peak_shaving": True})
    assert not control.engine.peak.enabled  # the Netherlands
    await put({"tariff_country": "BE", "tariff_region": "WAL"})
    assert not entry.runtime_data.control.engine.peak.enabled  # Wallonia: no capacity tariff
    hass.states.async_set("sensor.month_peak", "4.2", {"unit_of_measurement": "kW", "device_class": "power"})
    await put({"tariff_region": "VL", "peak_target_kw": 3.5, "peak_month_entity": "sensor.month_peak"})
    control = entry.runtime_data.control
    assert control.engine.peak.enabled and control.engine.peak.target_kw() == 3.5
    control.async_step()
    assert control.engine.peak.meter_month_peak_kw == 4.2
    await put({"peak_target_kw": None})
    assert entry.runtime_data.control.engine.peak.target_kw() == 4.2


async def test_peak_entities_and_the_card(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-capaciteitstarief §5/§6: entities only in Flanders; ``zephyr/peak`` for the card."""
    hass.config.country = "NL"
    entry = await _install_with_p1(hass, fake_sets)
    assert hass.states.get("switch.zephyr_peak_shaving") is None  # the Netherlands: no entities
    hass.config_entries.async_update_entry(entry, options={**entry.options, "tariff_country": "BE", "tariff_region": "VL"})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    switch = hass.states.get("switch.zephyr_peak_shaving")
    assert switch is not None and switch.state == "off"
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.zephyr_peak_shaving"}, blocking=True)
    await hass.async_block_till_done()
    control = entry.runtime_data.control
    assert control is not None and control.engine.peak.enabled
    await hass.services.async_call("number", "set_value", {"entity_id": "number.zephyr_peak_target", "value": 1.0}, blocking=True)
    await hass.async_block_till_done()
    assert entry.options["peak_target_kw"] == 2.5  # at least the billed minimum
    control.async_step()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.zephyr_month_peak") is not None
    assert hass.states.get("sensor.zephyr_quarter_peak_forecast") is not None

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/peak"})
    card = (await client.receive_json())["result"]
    assert card["enabled"] is True and card["possible"] is True and card["target_kw"] == 2.5
    assert card["tariff"]["source"] == "default" and card["tariff"]["eur_per_kw_month"] == pytest.approx(56 * 1.06 / 12, abs=0.01)
    assert card["reserve"]["source"] == "auto" and card["reserve"]["kwh"] > 0
    assert set(card) >= {"quarter", "month", "shaved", "failed", "exceeded"}
    await hass.services.async_call("number", "set_value", {"entity_id": "number.zephyr_peak_target", "value": 0}, blocking=True)
    await hass.async_block_till_done()
    assert "peak_target_kw" not in entry.options


async def test_settings_send_what_zephyr_uses_when_empty(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    """OPDRACHT-instellingen-eigen-waarde: ``auto_value`` for fields that are empty but used."""
    hass.config.country = "BE"
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)

    async def fields() -> dict[str, dict[str, Any]]:
        await client.send_json_auto_id({"type": "zephyr/settings/get"})
        view = (await client.receive_json())["result"]
        return {f["key"]: f for g in view["groups"] for f in g["fields"]}

    got = await fields()
    assert got["tariff_country"]["value"] is None and got["tariff_country"]["auto_value"] == "BE"  # from HA
    assert got["peak_target_kw"]["auto_value"] == 2.5
    assert got["peak_reserve_kwh"]["auto_value"] is not None
    for changes in ({"tariff_country": "NL"}, {"tariff_country": "BE", "tariff_grid_area": "fluvius_west", "tariff_supplier": "eneco_be"}):
        await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": changes})
        assert (await client.receive_json())["result"]["ok"] is True
        await hass.async_block_till_done()
    got = await fields()
    assert got["tariff_country"]["value"] == "BE" and got["tariff_country"]["auto_value"] == "BE"
    assert got["tariff_region"]["auto_value"] == "VL"  # the grid area's region
    assert got["tariff_fixed_month"]["auto_value"] > 0  # fee + data management incl. VAT
    await client.send_json_auto_id({"type": "zephyr/settings/set", "changes": {"tariff_supplier": "fixed", "tariff_fixed_supply": 0.30}})
    assert (await client.receive_json())["result"]["ok"] is True
    await hass.async_block_till_done()
    got = await fields()
    assert got["tariff_fixed_supply_offpeak"]["auto_value"] == 0.30
    assert entry.options["tariff_country"] == "BE"
