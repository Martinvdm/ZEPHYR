"""OPDRACHT-verbruikers-temperatuur in Home Assistant: learn against the outdoor temperature, forecast, show."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_shadow import P1, _install_with_p1

ENERGY = "sensor.airco_energy"
CLIMATE = "climate.airco"
WEATHER = "weather.forecast_home"

# A heated house: per day 1.5 kWh per degree day + 2 kWh standby, outdoor 0–12 °C.
A, B = 1.5, 2.0


def _day_temps(day_index: int) -> float:
    return float(day_index * 5 % 13)  # 0–12 °C


async def _energy(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> dict[datetime, float]:
    """The use that goes with ``_temps``: A × degree days (with the slow house) + B per day."""
    from custom_components.zephyr.core.degree_days import daily_degree_days

    dd = daily_degree_days(await _temps(hass, None, start, end))
    out: dict[datetime, float] = {}
    hour = start
    while hour < end:
        day = dt_util.as_local(hour).date().isoformat()
        out[hour] = (A * dd.get(day, 0.0) + B) / 24
        hour += timedelta(hours=1)
    return out


async def _temps(hass: HomeAssistant, entity: str | None, start: datetime, end: datetime) -> dict[str, list[float | None]]:
    out: dict[str, list[float | None]] = {}
    day = dt_util.as_local(start).date()
    index = 0
    while dt_util.start_of_local_day(day) < end:
        out[day.isoformat()] = [_day_temps(index)] * 24
        day += timedelta(days=1)
        index += 1
    return out


async def _forecast(hass: HomeAssistant, entity: str | None) -> dict[str, list[float | None]]:
    today = dt_util.now().date()
    return {today.isoformat(): [4.0] * 24, (today + timedelta(days=1)).isoformat(): [-2.0] * 24}


async def test_learns_the_line_and_forecasts_tomorrow(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    hass.states.async_set(ENERGY, "100.0", {"device_class": "energy", "unit_of_measurement": "kWh", "state_class": "total_increasing"})
    hass.states.async_set(CLIMATE, "heat", {"hvac_action": "heating"})
    hass.states.async_set(WEATHER, "cloudy", {"temperature": 4.0, "temperature_unit": "°C"})
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_entity": P1, "excluded_energy_entity": ENERGY, "excluded_climate_entity": CLIMATE}
    )
    await hass.async_block_till_done()

    first = {"energy_entity": ENERGY, "climate_entity": CLIMATE, "temperature": True, "heating_limit_c": 16}
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": [first], "weather_entity": "weather.none"})
    reply = (await client.receive_json())["result"]
    assert reply["ok"] is False and reply["errors"] == {"weather_entity": "not_weather"}
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": [first], "weather_entity": WEATHER})
    reply = (await client.receive_json())["result"]
    assert reply["ok"]
    await hass.async_block_till_done()
    assert entry.options["weather_entity"] == WEATHER and entry.options["excluded_aircos"][0]["temperature"] is True

    use = entry.runtime_data.temperature_use
    assert use is not None and use.enabled
    with (
        patch("custom_components.zephyr.temperature_use.async_energy_per_hour", _energy),
        patch("custom_components.zephyr.temperature_use.async_temperature_per_hour", _temps),
        patch("custom_components.zephyr.temperature_use.async_hourly_forecast", _forecast),
    ):
        await use.async_run(learn=True)
    fit: dict[str, Any] = use.learned["airco"]["fit"]
    assert fit["active"] and abs(fit["kwh_per_degree_day"] - A) < 0.05 and abs(fit["standby_kwh"] - B) < 0.2
    tomorrow = (dt_util.now().date() + timedelta(days=1)).isoformat()
    # −2 °C all day after a day of 4 °C: ±16.5 degree days → ±27 kWh.
    assert 24 < use.forecast["airco"]["kwh"][tomorrow] < 30

    # Step 2: the planner adds the correction for the cold day (no excluded profile: all to the house).
    from custom_components.zephyr.planner_runner import PlanRunner

    planner = entry.runtime_data.planner or PlanRunner(hass, entry.entry_id, dict(entry.options), entry.runtime_data)
    corr = use.corrections(tomorrow)
    assert corr is not None and corr["delta_kwh"] > 5
    noon = dt_util.start_of_local_day(dt_util.now().date() + timedelta(days=1)) + timedelta(hours=12)
    house, excluded = planner._temperature_part(dt_util.as_local(noon))
    assert house > 0 and excluded == 0.0
    day = sum(planner._temperature_part(dt_util.as_local(noon.replace(hour=h)))[0] for h in range(24)) * 4
    assert abs(day - corr["delta_kwh"]) < 0.01
    # With an excluded profile that holds half of the consumer's mean day, half goes to each part.
    planner.excluded_profile.mean = corr["baseline_kwh"] / 2 / 24
    planner.excluded_profile.mean_count = 1
    house, excluded = planner._temperature_part(dt_util.as_local(noon))
    assert excluded > 0 and abs(house - excluded) < 1e-6

    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    settings = (await client.receive_json())["result"]
    airco = settings["aircos"][0]
    assert airco["temperature"] is True and airco["heating_limit_c"] == 16.0
    assert airco["learned"]["active"] is True and airco["learned"]["needed_days"] == 10
    # Plan against reality: yesterday's forecast against what the counter measured.
    yesterday = (dt_util.now().date() - timedelta(days=1)).isoformat()
    use.expected["airco"][yesterday] = 20.0
    costs = entry.runtime_data.costs
    costs.days.setdefault(yesterday, {}).update({"quarters": 96, "ahead_quarters": 96, "ahead_load_kwh": 8.0, "load_kwh": 8.0})
    check = costs.plan_check(3)
    measured = use.learned["airco"]["days"][yesterday][1]
    row = next(i for i in check["days"] if i["date"] == yesterday)["consumers"][0]
    assert row["id"] == "airco" and row["expected"] == 20.0 and row["actual"] == measured
    assert check["summary"]["consumers"]["airco"]["days"] == 1
    assert "airco" in check["summary"]["consumer_names"]
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["temperature_use"]["weather_entity"] == WEATHER
    assert diag["temperature_use"]["consumers"]["airco"]["outdoor"] == "weather"


async def test_without_temperature_nothing_runs(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    entry = await _install_with_p1(hass, fake_sets)
    assert entry.runtime_data.temperature_use is not None and not entry.runtime_data.temperature_use.enabled
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["temperature_use"] is None


async def test_hourly_means_hold_a_value_until_the_next(hass: HomeAssistant) -> None:
    from custom_components.zephyr.temperature_use import hourly_means

    start = dt_util.start_of_local_day(dt_util.now().date())
    samples = [(start + timedelta(minutes=10), 4.0), (start + timedelta(minutes=40), 6.0), (start + timedelta(hours=3), 2.0)]
    out = hourly_means(samples, start, start + timedelta(hours=5))
    row = out[dt_util.as_local(start).date().isoformat()]
    assert row[0] == 5.0 and row[1] == 6.0 and row[2] == 6.0 and row[3] == 2.0 and row[4] == 2.0 and row[5] is None


async def test_heat_pump_may_run_from_the_battery_and_keeps_its_fields(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    """§1: a heat pump with two counters, no climate entity, not excluded (the battery may feed it);
    its correction goes all to the house. A panel that does not send the new fields keeps them."""
    from custom_components.zephyr.planner_runner import PlanRunner

    for entity in (ENERGY, "sensor.wp_out_kwh", "sensor.wp_in_kwh"):
        hass.states.async_set(entity, "10.0", {"device_class": "energy", "unit_of_measurement": "kWh", "state_class": "total_increasing"})
    hass.states.async_set(CLIMATE, "heat", {"hvac_action": "heating"})
    hass.states.async_set(WEATHER, "cloudy", {"temperature": 4.0, "temperature_unit": "°C"})
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    airco = {"energy_entity": ENERGY, "climate_entity": CLIMATE}
    heat_pump = {
        "name": "Warmtepomp",
        "kind": "heat_pump",
        "energy_entity": "sensor.wp_out_kwh",
        "energy_entities": ["sensor.wp_out_kwh", "sensor.wp_missing"],
        "climate_entity": CLIMATE,
        "temperature": True,
    }
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": [airco, heat_pump]})
    reply = (await client.receive_json())["result"]
    assert reply["ok"] is False and reply["errors"] == {"1.energy_entities.1": "not_found"}
    heat_pump["energy_entities"] = ["sensor.wp_out_kwh", "sensor.wp_in_kwh"]
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": [airco, heat_pump]})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    stored = entry.options["excluded_aircos"][1]
    assert stored["kind"] == "heat_pump" and stored["not_from_battery"] is False and stored["climate_entity"] is None

    control = entry.runtime_data.control
    assert [c.id for c in control.consumers] == ["airco", "airco_2"]
    assert [a.id for a in control.aircos] == ["airco"]  # only the air conditioner is excluded (B41)
    assert "airco_2" not in control.excluded.loads

    # The panel of before 0.8.246 sends only the old fields: the heat pump stays a heat pump.
    old_panel = [
        {"id": "airco", "energy_entity": ENERGY, "climate_entity": CLIMATE},
        {"id": "airco_2", "name": "Warmtepomp", "energy_entity": "sensor.wp_out_kwh"},
    ]
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": old_panel})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    kept = entry.options["excluded_aircos"][1]
    assert (
        kept["kind"] == "heat_pump" and kept["temperature"] is True and kept["energy_entities"] == ["sensor.wp_out_kwh", "sensor.wp_in_kwh"]
    )

    use = entry.runtime_data.temperature_use
    assert use is not None and [c.id for c in use.consumers] == ["airco_2"]
    calls: list[str] = []

    async def energy(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> dict[datetime, float]:
        calls.append(entity)
        return {k: v / 2 for k, v in (await _energy(hass, entity, start, end)).items()}  # two counters, half each

    with (
        patch("custom_components.zephyr.temperature_use.async_energy_per_hour", energy),
        patch("custom_components.zephyr.temperature_use.async_temperature_per_hour", _temps),
        patch("custom_components.zephyr.temperature_use.async_hourly_forecast", _forecast),
    ):
        await use.async_run(learn=True)
    assert sorted(calls) == ["sensor.wp_in_kwh", "sensor.wp_out_kwh"]
    assert abs(use.learned["airco_2"]["fit"]["kwh_per_degree_day"] - A) < 0.05  # the counters added up
    tomorrow = dt_util.now().date() + timedelta(days=1)
    corr = use.corrections(tomorrow.isoformat())
    assert corr is not None and sum(corr["hours"]) == 0 and sum(corr["house_hours"]) > 5
    planner = entry.runtime_data.planner or PlanRunner(hass, entry.entry_id, dict(entry.options), entry.runtime_data)
    planner.excluded_profile.mean, planner.excluded_profile.mean_count = 1.0, 1  # the air conditioner's profile
    noon = dt_util.as_local(dt_util.start_of_local_day(tomorrow) + timedelta(hours=12))
    house, excluded = planner._temperature_part(noon)
    assert house > 0 and excluded == 0.0

    # Plan Nu: the heat pump as an ordinary consumer, with its forecast spread over the hours.
    shown = use.plan_consumers()
    assert [c["id"] for c in shown] == ["airco_2"] and shown[0]["from_battery"] is True and shown[0]["kind"] == "heat_pump"
    day = shown[0]["days"][tomorrow.isoformat()]
    assert abs(sum(day["hours"]) - day["kwh"]) < 0.05 and len(day["hours"]) == 24

    # Stroom: power now and kWh today from its two counters.
    for value in ("10.4", "10.9"):
        hass.states.async_set("sensor.wp_out_kwh", value, {"device_class": "energy", "unit_of_measurement": "kWh"})
    hass.states.async_set("sensor.wp_in_kwh", "10.2", {"device_class": "energy", "unit_of_measurement": "kWh"})
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "zephyr/stroom"})
    devices = (await client.receive_json())["result"]["devices"]
    pump = next(d for d in devices if d["id"] == "airco_2")
    assert pump["kind"] == "heat_pump" and pump["from_battery"] is True and pump["name"] == "Warmtepomp"
    assert abs(pump["today_kwh"] - 1.1) < 0.001 and pump["power_w"] is not None and pump["power_w"] > 0
    assert all(d["id"] != "airco_2" or "excluded_w" not in d for d in devices)


async def test_a_charge_point_is_named_by_its_kind(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator) -> None:
    """OPDRACHT-ui-verbruiker-naam-per-soort: a heat pump and a charge point, no names. The charge
    point is out of the battery by default; its kind reaches Nu (excluded items), Stroom and the
    house list the settings read (tip at max grid import)."""
    for entity in ("sensor.wp_kwh", "sensor.ev_kwh"):
        hass.states.async_set(entity, "10.0", {"device_class": "energy", "unit_of_measurement": "kWh", "state_class": "total_increasing"})
    hass.states.async_set("sensor.ev_w", "4000", {"device_class": "power", "unit_of_measurement": "W"})
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    consumers = [
        {"kind": "heat_pump", "energy_entity": "sensor.wp_kwh"},
        {"kind": "ev", "energy_entity": "sensor.ev_kwh", "power_entity": "sensor.ev_w", "temperature": True},
    ]
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": consumers})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    stored = entry.options["excluded_aircos"][1]
    assert stored["kind"] == "ev" and stored["not_from_battery"] is True and stored["temperature"] is False
    control = entry.runtime_data.control
    assert [a.kind for a in control.aircos] == ["ev"]

    from custom_components.zephyr.websocket_api import _excluded

    excluded = _excluded(control)
    assert excluded is not None
    items = excluded["items"]
    assert [(i["kind"], i["name"]) for i in items] == [("ev", None)]

    await client.send_json_auto_id({"type": "zephyr/stroom"})
    devices = (await client.receive_json())["result"]["devices"]
    assert {d["id"]: d["kind"] for d in devices if d["id"].startswith("airco")} == {"airco": "heat_pump", "airco_2": "ev"}

    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    house = (await client.receive_json())["result"]["house"]
    assert any(d["kind"] == "ev" for d in house)


# --- OPDRACHT-airco-koelgrens: cooling beside heating -------------------------------------------

AC, BC = 0.8, 1.0
"""Summer: 0.8 kWh per cooling degree day + 1 kWh standby."""


def _hot(day_index: int) -> float:
    return 20.0 + float(day_index * 7 % 13)  # 20–32 °C


async def _hot_temps(hass: HomeAssistant, entity: str | None, start: datetime, end: datetime) -> dict[str, list[float | None]]:
    out: dict[str, list[float | None]] = {}
    day = dt_util.as_local(start).date()
    index = 0
    while dt_util.start_of_local_day(day) < end:
        out[day.isoformat()] = [_hot(index)] * 24
        day += timedelta(days=1)
        index += 1
    return out


async def _hot_energy(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> dict[datetime, float]:
    from custom_components.zephyr.core.degree_days import daily_degree_days

    cdd = daily_degree_days(await _hot_temps(hass, None, start, end), 22.0, cooling=True)
    out: dict[datetime, float] = {}
    hour = start
    while hour < end:
        day = dt_util.as_local(hour).date().isoformat()
        out[hour] = (AC * cdd.get(day, 0.0) + BC) / 24
        hour += timedelta(hours=1)
    return out


async def _hot_forecast(hass: HomeAssistant, entity: str | None) -> dict[str, list[float | None]]:
    today = dt_util.now().date()
    return {today.isoformat(): [24.0] * 24, (today + timedelta(days=1)).isoformat(): [30.0] * 24}


async def _cooling_airco(hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator, modes: list[str]) -> Any:
    hass.states.async_set(ENERGY, "100.0", {"device_class": "energy", "unit_of_measurement": "kWh", "state_class": "total_increasing"})
    mode = "cool" if "cool" in modes else "heat"
    hass.states.async_set(CLIMATE, mode, {"hvac_action": f"{mode}ing", "hvac_modes": modes})
    hass.states.async_set(WEATHER, "sunny", {"temperature": 28.0, "temperature_unit": "°C"})
    entry = await _install_with_p1(hass, fake_sets)
    client = await hass_ws_client(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_entity": P1, "excluded_energy_entity": ENERGY, "excluded_climate_entity": CLIMATE}
    )
    await hass.async_block_till_done()
    first = {"energy_entity": ENERGY, "climate_entity": CLIMATE, "temperature": True, "heating_limit_c": 16, "cooling_limit_c": 22}
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": [first], "weather_entity": WEATHER})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    return entry, client


async def test_cooling_is_learned_beside_last_winters_heating(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry, client = await _cooling_airco(hass, fake_sets, hass_ws_client, ["off", "heat", "cool", "dry"])
    assert entry.options["excluded_aircos"][0]["cooling_limit_c"] == 22.0
    use = entry.runtime_data.temperature_use
    # Last winter's heating days, kept from then (the dataset per mode, OPDRACHT §3).
    winter = {f"2026-01-{d:02d}": [float(d % 10 + 2), round(A * (d % 10 + 2) + B, 3), 20] for d in range(1, 31)}
    use.learned["airco"] = {"modes": {"heat": {"days": winter}, "cool": {"days": {}}}, "imported": True}
    with (
        patch("custom_components.zephyr.temperature_use.async_energy_per_hour", _hot_energy),
        patch("custom_components.zephyr.temperature_use.async_temperature_per_hour", _hot_temps),
        patch("custom_components.zephyr.temperature_use.async_hourly_forecast", _hot_forecast),
    ):
        await use.async_run(learn=True)
    learned = use.learned["airco"]
    cool = learned["modes"]["cool"]["fit"]
    assert cool["active"] and abs(cool["kwh_per_degree_day"] - AC) < 0.05 and abs(cool["standby_kwh"] - BC) < 0.2
    heat = learned["modes"]["heat"]["fit"]
    assert heat["active"] and abs(heat["kwh_per_degree_day"] - A) < 0.05  # the winter is still there
    # Tomorrow 30 °C all day after a day of 24 °C: ±7.4 cooling degree days → ±7 kWh.
    tomorrow = (dt_util.now().date() + timedelta(days=1)).isoformat()
    assert 5.5 < use.forecast["airco"]["kwh"][tomorrow] < 8.5
    corr = use.corrections(tomorrow)
    assert corr is not None and corr["delta_kwh"] > 0
    await client.send_json_auto_id({"type": "zephyr/settings/get"})
    airco = (await client.receive_json())["result"]["aircos"][0]
    assert airco["cooling_limit_c"] == 22.0 and airco["can_cool"] is True
    view = airco["learned"]
    assert view["can_cool"] is True and view["modes"]["cool"]["active"] is True and view["modes"]["heat"]["active"] is True
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["temperature_use"]["consumers"]["airco"]["can_cool"] is True


async def test_the_hour_modes_split_a_day_and_a_heat_only_unit_has_no_cooling(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry, _client = await _cooling_airco(hass, fake_sets, hass_ws_client, ["off", "heat"])
    use = entry.runtime_data.temperature_use
    assert not use.can_cool(use.consumers[0])
    with (
        patch("custom_components.zephyr.temperature_use.async_energy_per_hour", _hot_energy),
        patch("custom_components.zephyr.temperature_use.async_temperature_per_hour", _hot_temps),
        patch("custom_components.zephyr.temperature_use.async_hourly_forecast", _hot_forecast),
    ):
        await use.async_run(learn=True)
    assert use.learned["airco"]["modes"]["cool"]["fit"] is None and "cool" not in use.learned_view("airco")["modes"]
    assert not use.learned["airco"]["modes"]["cool"]["days"]

    # A unit that can cool: yesterday heated in the morning and cooled in the afternoon (sampled).
    hass.states.async_set(CLIMATE, "cool", {"hvac_action": "cooling", "hvac_modes": ["off", "heat", "cool"]})
    yesterday = dt_util.now().date() - timedelta(days=1)
    log = use.hour_modes.setdefault("airco", {})
    for h in range(24):
        log[f"{yesterday.isoformat()}T{h:02d}"] = {"heat": 12} if h < 12 else {"cool": 12}
    with (
        patch("custom_components.zephyr.temperature_use.async_energy_per_hour", _hot_energy),
        patch("custom_components.zephyr.temperature_use.async_temperature_per_hour", _hot_temps),
        patch("custom_components.zephyr.temperature_use.async_hourly_forecast", _hot_forecast),
    ):
        await use.async_run(learn=True)
    modes = use.learned["airco"]["modes"]
    day = yesterday.isoformat()
    total = use.learned["airco"]["days"][day][1]
    assert modes["heat"]["days"][day][1] == pytest.approx(total / 2, abs=0.01)
    assert modes["cool"]["days"][day][1] == pytest.approx(total / 2, abs=0.01)
    assert modes["heat"]["days"][day][2] == 12 and modes["cool"]["days"][day][2] == 12


async def test_the_statistics_of_last_year_fill_both_datasets_once(
    hass: HomeAssistant, fake_sets: FakeSets, hass_ws_client: WebSocketGenerator
) -> None:
    entry, client = await _cooling_airco(hass, fake_sets, hass_ws_client, ["off", "heat", "cool"])
    outdoor = "sensor.outdoor_temperature"
    hass.states.async_set(outdoor, "10", {"unit_of_measurement": "°C", "state_class": "measurement"})
    first = {"energy_entity": ENERGY, "climate_entity": CLIMATE, "temperature": True, "outdoor_entity": outdoor}
    await client.send_json_auto_id({"type": "zephyr/aircos/update", "aircos": [first], "weather_entity": WEATHER})
    assert (await client.receive_json())["result"]["ok"]
    await hass.async_block_till_done()
    use = entry.runtime_data.temperature_use

    async def year_temps(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> dict[str, list[float | None]]:
        out: dict[str, list[float | None]] = {}
        day = dt_util.as_local(start).date()
        while dt_util.start_of_local_day(day) < end:
            # Winter 0–12 °C, summer 20–32 °C.
            t = _day_temps(day.toordinal()) if day.month in (11, 12, 1, 2, 3) else _hot(day.toordinal()) if day.month in (6, 7, 8) else 17.0
            out[day.isoformat()] = [t] * 24
            day += timedelta(days=1)
        return out

    async def year_energy(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> dict[datetime, float]:
        from custom_components.zephyr.core.degree_days import daily_degree_days

        temps = await year_temps(hass, entity, start, end)
        dd = daily_degree_days(temps, 16.0)
        cdd = daily_degree_days(temps, 22.0, cooling=True)
        out: dict[datetime, float] = {}
        hour = start
        while hour < end:
            day = dt_util.as_local(hour).date().isoformat()
            out[hour] = (A * dd.get(day, 0.0) + AC * cdd.get(day, 0.0) + 1.0) / 24
            hour += timedelta(hours=1)
        return out

    with (
        patch("custom_components.zephyr.temperature_use.async_energy_per_hour", year_energy),
        patch("custom_components.zephyr.temperature_use.async_temperature_stats_per_hour", year_temps),
        patch("custom_components.zephyr.temperature_use.async_temperature_per_hour", year_temps),
        patch("custom_components.zephyr.temperature_use.async_hourly_forecast", _hot_forecast),
    ):
        await use.async_run(learn=True)
    learned = use.learned["airco"]
    assert learned["imported"] is True and learned["import"]["days_heat"] > 30 and learned["import"]["days_cool"] > 30
    assert learned["modes"]["heat"]["fit"]["active"] and learned["modes"]["cool"]["fit"]["active"]
    assert abs(learned["modes"]["cool"]["fit"]["kwh_per_degree_day"] - AC) < 0.1
