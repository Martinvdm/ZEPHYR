"""OPDRACHT-solcast-andere-dag-nl-namen: the other Solcast days by the entity registry."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zephyr.config_flow import suggest_solar
from custom_components.zephyr.solar_recorder import SolarRecorder, solar_entities

TODAY = "sensor.solcast_pv_forecast_voorspelling_vandaag"
TOMORROW = "sensor.solcast_pv_forecast_voorspelling_morgen"
DAY_3 = "sensor.solcast_pv_forecast_voorspelling_dag_3"


def _half_hours(day: int, kw: float = 1.0, hours: int = 2) -> list[dict[str, Any]]:
    start = dt_util.start_of_local_day() + timedelta(days=day, hours=12)
    return [{"period_start": start + timedelta(minutes=30 * i), "pv_estimate": kw} for i in range(hours * 2)]


def _register(hass: HomeAssistant, with_day_3: bool = False) -> None:
    entry = MockConfigEntry(domain="solcast_solar")
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    days = [("forecast_today", TODAY), ("forecast_tomorrow", TOMORROW)] + ([("forecast_day_3", DAY_3)] if with_day_3 else [])
    for key, entity_id in days:
        registry.async_get_or_create(
            "sensor",
            "solcast_solar",
            f"solcast_{key}",
            config_entry=entry,
            translation_key=key,
            suggested_object_id=entity_id.split(".", 1)[1],
        )
    # Another sensor of the same entry is no day.
    registry.async_get_or_create("sensor", "solcast_solar", "solcast_api_used", config_entry=entry, translation_key="api_counter")


async def test_dutch_entity_ids_give_both_days_and_day_3(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    _register(hass, with_day_3=True)
    # Today's sensor runs into tomorrow: that overlap counts once.
    hass.states.async_set(TODAY, "2", {"detailedForecast": _half_hours(0) + _half_hours(1)})
    hass.states.async_set(TOMORROW, "2", {"detailedForecast": _half_hours(1)})
    hass.states.async_set(DAY_3, "1", {"detailedForecast": _half_hours(2, kw=0.5)})
    assert solar_entities(hass, TOMORROW) == [TOMORROW, TODAY, DAY_3]
    recorder = SolarRecorder(hass, "test", {"solar_forecast_entity": TOMORROW})
    assert len(recorder.forecast_periods()) == 12  # 3 days × 4 half hours, the overlap once
    days = list(recorder.forecast_days().values())
    assert days == [2.0, 2.0, 1.0]


async def test_a_sensor_without_registry_keeps_the_name_rule(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.my_template_forecast", "2", {"detailedForecast": _half_hours(1)})
    assert solar_entities(hass, "sensor.my_template_forecast") == ["sensor.my_template_forecast"]
    recorder = SolarRecorder(hass, "test", {"solar_forecast_entity": "sensor.my_template_forecast"})
    assert len(recorder.forecast_periods()) == 4
    # A Dutch name without registry: its sibling by name.
    assert solar_entities(hass, "sensor.x_voorspelling_morgen") == ["sensor.x_voorspelling_morgen", "sensor.x_voorspelling_vandaag"]


async def test_the_config_flow_suggests_solcast_tomorrow_by_the_registry(hass: HomeAssistant) -> None:
    _register(hass)
    forecast, _energy = suggest_solar(hass)
    assert forecast == TOMORROW
