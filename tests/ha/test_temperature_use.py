"""OPDRACHT-verbruikers-temperatuur in Home Assistant: learn against the outdoor temperature, forecast, show."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import patch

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
