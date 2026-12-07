"""The panel in the sidebar and the websocket subscription (SPEC-ui §2, §3; UI-1)."""

from __future__ import annotations

import json
from collections.abc import Generator
from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.panel import CARDS_JS, FRONTEND_DIR, ICONS_JS, PANEL_URL, WEBCOMPONENT

from .conftest import FakeSets
from .test_planner import PRICE, _set_prices
from .test_shadow import P1, _install_with_p1


@pytest.fixture
def frontend(hass: HomeAssistant) -> Generator[dict[str, Any]]:
    """A stand-in for HA's frontend: records panel and static-path registrations."""
    calls: dict[str, Any] = {"register": AsyncMock(), "remove": MagicMock(), "extra_js": MagicMock()}
    hass.config.components.add("frontend")
    http = MagicMock()
    http.async_register_static_paths = AsyncMock()
    calls["http"] = http
    with (
        patch.object(hass, "http", http),
        patch("homeassistant.components.panel_custom.async_register_panel", calls["register"]),
        patch("homeassistant.components.frontend.async_remove_panel", calls["remove"]),
        patch("homeassistant.components.frontend.add_extra_js_url", calls["extra_js"]),
    ):
        yield calls


def test_built_panel_is_shipped() -> None:
    """HACS only ships custom_components/: the built module, fonts and logo must be there."""
    assert (FRONTEND_DIR / f"{WEBCOMPONENT}.js").is_file()
    assert (FRONTEND_DIR / "logo.png").is_file()
    assert (FRONTEND_DIR / ICONS_JS).is_file()
    assert (FRONTEND_DIR / "fonts" / "LICENSE.txt").is_file()
    assert len(list((FRONTEND_DIR / "fonts").glob("*.woff2"))) == 4


async def test_panel_registered_while_loaded(hass: HomeAssistant, fake_sets: FakeSets, frontend: dict[str, Any]) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    await hass.async_block_till_done()

    frontend["http"].async_register_static_paths.assert_awaited_once()
    static = frontend["http"].async_register_static_paths.await_args.args[0][0]
    assert static.url_path == "/zephyr_static"
    assert static.path == str(FRONTEND_DIR)
    assert frontend["register"].await_count == 1  # the reload by the options flow keeps the panel
    frontend["remove"].assert_not_called()
    kwargs = frontend["register"].await_args.kwargs
    assert kwargs["frontend_url_path"] == PANEL_URL
    assert kwargs["webcomponent_name"] == WEBCOMPONENT
    assert kwargs["sidebar_title"] == "Zephyr"
    assert kwargs["require_admin"] is False
    assert kwargs["module_url"].startswith("/zephyr_static/zephyr-panel.js?v=")
    assert kwargs["sidebar_icon"] == "zephyr:logo"
    # The sidebar icon and the small loader of the dashboard cards, once each.
    urls = [c.args[1] for c in frontend["extra_js"].call_args_list]
    assert len(urls) == 2
    assert urls[0].startswith("/zephyr_static/zephyr-icons.js?v=")
    assert urls[1].startswith("/zephyr_static/zephyr-cards.js?v=")
    assert (FRONTEND_DIR / CARDS_JS).is_file() and (FRONTEND_DIR / "zephyr-cards-impl.js").is_file()

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    frontend["remove"].assert_not_called()

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    frontend["remove"].assert_called_once()
    assert frontend["remove"].call_args.args[1] == PANEL_URL


async def test_no_panel_without_frontend(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    """Without HA's frontend (tests, minimal installs) the integration still loads."""
    entry = await _install_with_p1(hass, fake_sets)
    assert entry.state.value == "loaded"


async def test_subscribe_without_installation(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/subscribe"})
    msg = await client.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "not_loaded"


async def test_subscribe_sends_now_and_updates(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, freezer: FrozenDateTimeFactory
) -> None:
    client = await hass_ws_client(hass)  # authenticate before moving the clock (the token has a lifetime)
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, 20, 0, 0, tzinfo=dt_util.get_default_time_zone()))
    _set_prices(hass)
    entry = await _install_with_p1(hass, fake_sets)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, "price_entity": PRICE, "plan_buffer": 10})
    await hass.async_block_till_done()
    for _ in range(3):
        freezer.tick(timedelta(seconds=5))
        hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    await client.send_json_auto_id({"type": "zephyr/subscribe"})
    msg = await client.receive_json()
    assert msg["success"] is True
    sub_id = msg["id"]

    msg = await client.receive_json()
    assert msg["id"] == sub_id
    assert msg["event"]["type"] == "now"
    now = msg["event"]["data"]
    assert now["mode"] == "zero_meter"
    assert "dynamic_forecasting" in now["modes"]
    assert now["live"] is False
    assert now["grid_measured_w"] == 300  # shadow mode: the real meter next to the computed grid_w
    assert now["action"] in ("charge", "deliver", "hold", "standby")
    assert set(now["reason"]) == {"nl", "en"}
    assert now["soc"] is not None and now["capacity_kwh"] > 0
    assert (now["min_soc"], now["max_soc"], now["buffer_pct"]) == (10.0, 100.0, 10.0)
    assert (now["sets_online"], now["sets_total"]) == (1, 1)
    assert now["price_entity"] is True
    plan = now["plan"]
    assert plan is not None and plan["state"] == "active"
    assert set(plan["reason"]) == {"nl", "en"}
    assert plan["price_now"]["import"] > 0
    assert plan["next"] is None or plan["next"]["action"] in ("charge", "hold", "deliver", "export")

    # A new P1 value leads to an update, but not more often than every 2 s.
    freezer.tick(timedelta(seconds=3))
    hass.states.async_set(P1, "900", {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    msg = await client.receive_json()
    assert msg["event"]["type"] == "now"

    # Unsubscribe: no more updates.
    await client.send_json_auto_id({"type": "unsubscribe_events", "subscription": sub_id})
    msg = await client.receive_json()
    assert msg["success"] is True

    # A reload tells a new subscriber's panel to subscribe again.
    await client.send_json_auto_id({"type": "zephyr/subscribe"})
    msg = await client.receive_json()
    second = msg["id"]
    msg = await client.receive_json()
    assert msg["event"]["type"] == "now"
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    msg = await client.receive_json()
    assert msg["id"] == second
    assert msg["event"] == {"type": "unloaded"}


async def test_subscribe_without_price_source(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/subscribe"})
    assert (await client.receive_json())["success"] is True
    now = (await client.receive_json())["event"]["data"]
    assert now["price_entity"] is False
    assert now["plan"] is None
    assert now["modes"] == ["standby", "fast_charge", "fast_discharge", "zero_meter"]
    assert now["previous_mode"] == "zero_meter"
    mode_entity, live_entity = now["entities"]["mode"], now["entities"]["live"]
    assert mode_entity.startswith("select.") and hass.states.get(mode_entity) is not None
    assert live_entity.startswith("switch.") and hass.states.get(live_entity) is not None


async def test_plan_command(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, freezer: FrozenDateTimeFactory
) -> None:
    """zephyr/plan: every quarter of today and tomorrow, past ones with prices only (UI-2)."""
    client = await hass_ws_client(hass)
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, 20, 0, 0, tzinfo=dt_util.get_default_time_zone()))
    _set_prices(hass)
    entry = await _install_with_p1(hass, fake_sets)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, "price_entity": PRICE})
    await hass.async_block_till_done()
    for _ in range(3):
        freezer.tick(timedelta(seconds=5))
        hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    await client.send_json_auto_id({"type": "zephyr/plan"})
    msg = await client.receive_json()
    assert msg["success"] is True
    view = msg["result"]
    assert view["state"] == "active"
    assert set(view["reason"]) == {"nl", "en"}
    assert view["tomorrow_known_at"] is not None
    quarters = view["quarters"]
    assert len(quarters) == 192
    assert quarters[0]["start"] == "2026-11-25T23:00:00+00:00"
    assert quarters[0]["past"] is True and quarters[0]["action"] is None and quarters[0]["buy"] > quarters[0]["market"]
    assert quarters[80]["past"] is False and quarters[80]["action"] in ("charge", "hold", "deliver")
    assert quarters[80]["soc"] is not None
    assert view["blocks"] and all("solar_kwh" in b for b in view["blocks"])

    # After 20:15 the cost log has closed 20:00–20:15: the panel shows what happened (UI-3).
    # (Asked from the planner directly: 16 minutes of fake time would close the test's websocket.)
    await client.close()
    for _ in range(16):
        freezer.tick(timedelta(seconds=60))
        hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    planner = entry.runtime_data.planner
    assert planner is not None
    quarters = planner.view()["quarters"]
    past = quarters[80]
    assert past["past"] is True
    assert past["action"] in ("charge", "deliver", "hold")
    assert past["soc"] is not None
    assert past["buy"] is not None
    assert quarters[81]["past"] is False


async def test_plan_command_without_price_source(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/plan"})
    msg = await client.receive_json()
    assert msg["success"] is False
    assert msg["error"]["code"] == "no_price_source"


async def test_sets_command(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """zephyr/sets: one set with its four packs, cell balance and history; the set's own serial and
    IP to tell sets apart (1-12), no pack serials (UI-4)."""
    entry = await _install_with_p1(hass, fake_sets)
    for coordinator in entry.runtime_data.coordinators.values():
        await coordinator.async_refresh()  # a report after the pack recorder started
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/sets"})
    msg = await client.receive_json()
    assert msg["success"] is True
    view = msg["result"]
    assert len(view["sets"]) == 1
    s = view["sets"][0]
    assert s["number"] == 1 and s["online"] is True
    assert s["capacity_kwh"] == pytest.approx(11.04)
    assert s["limits"] == {"min": 10.0, "max": 100.0} or s["limits"]["min"] is not None
    packs = s["packs"]
    assert [p["built_in"] for p in packs] == [True, False, False, False]
    assert [p["model"] for p in packs[1:]] == ["AB3000L"] * 3
    assert [p["number"] for p in packs] == [1, 1, 2, 3]
    built_in, first = packs[0], packs[1]
    assert built_in["capacity_kwh"] == pytest.approx(2.40)
    # 3.27–3.28 V at 53 %: shown, but not judged (middle of the curve, SPEC-celbalans)
    assert built_in["cell_delta_mv"] == 10 and built_in["cell_judged"] is False and built_in["cell_status"] is None
    assert first["capacity_kwh"] == pytest.approx(2.88)
    assert first["cell_delta_mv"] == 0
    assert first["temp"] == pytest.approx(12.0)
    assert first["energy_kwh"] == pytest.approx(2.88 * 0.54, abs=0.01)
    assert len(first["history"]) == 7
    assert built_in["history"][-1]["max_mv"] is None  # not judged at 53 %
    assert first["history"][-1]["max_mv"] is None
    text = json.dumps(view)
    for serial in {p.serial for p in entry.runtime_data.coordinators[s["id"]].data.report.packs}:
        assert serial not in text
    coordinator = entry.runtime_data.coordinators[s["id"]]
    assert s["serial"] == coordinator.data.report.serial and s["host"] == coordinator.host
    assert s["name"] is None and s["phase"] is None and s["phase_suggestion"] is None


async def test_battery_days_command(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """zephyr/battery_days: 7 days from the cost log, today last; usable capacity from the limits."""
    entry = await _install_with_p1(hass, fake_sets)
    costs = entry.runtime_data.costs
    assert costs is not None
    start = dt_util.as_utc(dt_util.start_of_local_day()) + timedelta(hours=1)
    costs.current.append(
        {"start": start.isoformat(), "charge_kwh": 1.0, "discharge_kwh": 0.0, "solar_kwh": 0.0, "house_kwh": 0.2, "buy": 0.21, "soc": 60}
    )
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/battery_days"})
    msg = await client.receive_json()
    assert msg["success"] is True
    view = msg["result"]
    assert len(view["days"]) == 7
    today = view["days"][-1]
    assert today["date"] == dt_util.now().date().isoformat()
    assert today["grid_battery"] == pytest.approx(1.0) and today["soc_max"] == 60
    assert view["week"]["grid_price"] == pytest.approx(0.21)
    settings = entry.runtime_data.control.engine.settings
    assert view["usable_kwh"] == pytest.approx(11.04 * (settings.max_soc - settings.min_soc) / 100, abs=0.01)


async def test_events_for_the_screen_diagnose(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, freezer: FrozenDateTimeFactory
) -> None:
    client = await hass_ws_client(hass)
    entry = await _install_with_p1(hass, fake_sets)
    for watts in ("300", "900"):
        freezer.tick(timedelta(seconds=5))
        hass.states.async_set(P1, watts, {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    # Through the mode entity, like the panel does: the event list shows the change.
    now = (await _first_now(client))["entities"]
    await hass.services.async_call("select", "select_option", {"entity_id": now["mode"], "option": "standby"}, blocking=True)
    await client.send_json_auto_id({"type": "zephyr/events"})
    msg = await client.receive_json()
    assert msg["success"] is True
    view = msg["result"]
    assert view["entry_id"] == entry.entry_id
    assert view["shadow"] is True
    assert view["profile"] is None  # no planner without a price sensor
    assert any(e["kind"] == "reason" and e["text"] is not None for e in view["events"])
    assert any(e["kind"] == "mode" and e["mode"] == "standby" for e in view["events"])
    assert all("time" in e for e in view["events"])
    assert [s["number"] for s in view["sets"]] == [1]
    assert set(view["sets"][0]) == {
        "number",
        "ram_24h",
        "flash_24h",
        "relay_commanded_24h",
        "set_switches_24h",
        "set_source",
        "failed_24h",
        "last_error",
        "days",
    }
    days = view["sets"][0]["days"]
    assert days and len(days) <= 7  # OPDRACHT-apparaten-relais-naar-paneel §2
    assert set(days[-1]["relay_by_cause"]) >= {"start", "stop", "direction", "standby"}
    assert days[-1]["relay_by_cause"].get("set", 0) >= 0
    assert view["sets"][0]["failed_24h"] == 0


async def test_events_without_installation(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/events"})
    msg = await client.receive_json()
    assert msg["success"] is False and msg["error"]["code"] == "not_loaded"


async def _first_now(client: Any) -> dict[str, Any]:
    await client.send_json_auto_id({"type": "zephyr/subscribe"})
    assert (await client.receive_json())["success"] is True
    data: dict[str, Any] = (await client.receive_json())["event"]["data"]
    return data


async def test_set_name_and_phase(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """Own name and phase per set from the panel: stored, title updated, no reload; the name,
    serial and IP stay out of the diagnostics (OPDRACHT-sets-naam-fase)."""
    import dataclasses

    from custom_components.zephyr.core.models import AcMode
    from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

    entry = await _install_with_p1(hass, fake_sets)
    runtime = entry.runtime_data
    key, coordinator = next(iter(runtime.coordinators.items()))
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "name": "Schuur links", "phase": "L5"}]})
    assert (await client.receive_json())["success"] is False
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "name": " Schuur links ", "phase": "L2"}]})
    msg = await client.receive_json()
    assert msg["success"] is True and msg["result"] == {"changed": 1, "reload": False}
    await hass.async_block_till_done()
    assert entry.runtime_data is runtime  # not reloaded
    subentry = entry.subentries[coordinator.subentry_id]
    assert subentry.data["name"] == "Schuur links" and subentry.data["phase"] == "L2"
    assert subentry.title.startswith("Schuur links · ")
    assert coordinator.display_name == "Schuur links" and coordinator.phase == "L2"
    await client.send_json_auto_id({"type": "zephyr/sets"})
    s = (await client.receive_json())["result"]["sets"][0]
    assert s["name"] == "Schuur links" and s["phase"] == "L2" and s["group"] is None
    # OPDRACHT-groepszekering-per-fase §2: a circuit per set, live.
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "group": "E"}]})
    assert (await client.receive_json())["success"] is False
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "group": "B"}]})
    assert (await client.receive_json())["success"] is True
    assert coordinator.own.group == "B"
    assert next(v for v in runtime.control._views() if v.key == key).fuse_group == "B"
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "group": ""}]})
    assert (await client.receive_json())["success"] is True and coordinator.own.group is None

    # A command from someone else, reached two reads later: the start time.
    old = coordinator.data.report
    new = dataclasses.replace(old, ac_mode=AcMode.DELIVER, output_limit=800, output_home_power=0.0)
    coordinator._watch_events(100.0, old, new)
    coordinator._watch_events(105.0, new, new)
    coordinator._watch_events(110.0, new, dataclasses.replace(new, output_home_power=600.0))
    kinds = [e[1] for e in coordinator.events]
    assert kinds == ["limit", "reached"]
    assert coordinator.events[-1][2]["after_s"] == 10.0

    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = json.dumps(diag)
    assert "Schuur links" not in text
    assert coordinator.serial not in text and coordinator.host not in text
    d = diag["sets"][0]
    assert d["phase"] == "L2" and d["config"]["name_set"] is True
    assert [e[1] for e in d["events"]] == ["limit", "reached"]
    assert diag["history_grid"]["columns"][:2] == ["time", "grid_avg_w"]

    # Clearing goes back to "Set 1", still without a reload.
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "name": "", "phase": None}]})
    assert (await client.receive_json())["success"] is True
    await hass.async_block_till_done()
    assert entry.runtime_data is runtime
    assert coordinator.display_name == "Set 1" and coordinator.phase is None
    assert entry.subentries[coordinator.subentry_id].title.startswith("Set 1 · ")


async def test_settings_per_set(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-verdeler-opties §1: Set gebruiken, own maximum, own minimum SOC and capacity per set, live."""
    entry = await _install_with_p1(hass, fake_sets)
    runtime = entry.runtime_data
    key, coordinator = next(iter(runtime.coordinators.items()))
    client = await hass_ws_client(hass)
    # The only set cannot be switched off, and the own minimum must be above the general one.
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "use": False}]})
    assert (await client.receive_json())["success"] is False
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [{"id": key, "min_soc": 5}]})
    assert (await client.receive_json())["success"] is False
    update = {"id": key, "max_charge": 600, "max_deliver": 500, "min_soc": 30, "capacity_kwh": 2.5}
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [update]})
    msg = await client.receive_json()
    assert msg["success"] is True and msg["result"]["reload"] is False
    await hass.async_block_till_done()
    assert coordinator.own.max_deliver == 500 and coordinator.own.min_soc == 30 and coordinator.capacity_override == 2.5
    subentry = entry.subentries[coordinator.subentry_id]
    assert subentry.data["max_deliver"] == 500 and subentry.data["capacity_override"] == 2.5
    await client.send_json_auto_id({"type": "zephyr/sets"})
    shown = (await client.receive_json())["result"]["sets"][0]
    assert shown["use"] is True and shown["max_charge"] == 600 and shown["min_soc"] == 30 and shown["capacity_override_kwh"] == 2.5
    view = next(v for v in runtime.control._views() if v.key == key)
    assert (view.own_max_charge, view.own_max_deliver, view.own_min_soc, view.enabled) == (600, 500, 30.0, True)
    # Emptied: back to the device's own values.
    clear = {"id": key, "max_charge": None, "max_deliver": None, "min_soc": None, "capacity_kwh": None}
    await client.send_json_auto_id({"type": "zephyr/sets/update", "sets": [clear]})
    assert (await client.receive_json())["success"] is True
    assert coordinator.own.max_charge is None and coordinator.capacity_override is None
    assert "max_charge" not in entry.subentries[coordinator.subentry_id].data
