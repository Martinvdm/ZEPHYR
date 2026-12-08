"""The planner in Home Assistant, shadow only (SPEC-planner §4, §5; PT1, PT2, PT5, PT8, PT11)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.core.forecast_plan import local_midnight
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_shadow import P1, _install_with_p1

PRICE = "sensor.nordpool_test"
SOLCAST_TOMORROW = "sensor.solcast_pv_forecast_forecast_tomorrow"
SOLCAST_TODAY = "sensor.solcast_pv_forecast_forecast_today"
DAY = [0.05] * 6 + [0.15] * 11 + [0.40] * 4 + [0.15] * 3


@pytest.fixture(autouse=True)
async def _test_day(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Every test starts on 26-11-2026 in Amsterdam, so prices set before `_setup` are for that day (not the real one)."""
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, 0, 0, 0, tzinfo=dt_util.get_default_time_zone()))


def _raw(day_offset: int, prices: list[float]) -> list[dict[str, Any]]:
    start = dt_util.start_of_local_day() + timedelta(days=day_offset)
    return [{"start": start + timedelta(hours=h), "end": start + timedelta(hours=h + 1), "value": v} for h, v in enumerate(prices)]


def _set_prices(hass: HomeAssistant, today: int = 0, tomorrow: bool = True) -> None:
    hass.states.async_set(
        PRICE,
        "0.1",
        {"raw_today": _raw(today, DAY), "raw_tomorrow": _raw(today + 1, DAY) if tomorrow else [], "unit": "kWh"},
    )


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: int, step: int = 5) -> None:
    for _ in range(seconds // step):
        freezer.tick(timedelta(seconds=step))
        hass.states.async_set(P1, "300", {"device_class": "power", "unit_of_measurement": "W"}, force_update=True)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()


async def _setup(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, at: tuple[int, int], **options: Any) -> Any:
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, *at, 0, tzinfo=dt_util.get_default_time_zone()))
    entry = await _install_with_p1(hass, fake_sets)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, **options})
    await hass.async_block_till_done()
    return entry


async def test_plan_in_shadow_mode(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, 1, 0, 0, tzinfo=dt_util.get_default_time_zone()))
    _set_prices(hass)
    half_hours = [
        {"period_start": dt_util.start_of_local_day() + timedelta(days=1, hours=12, minutes=30 * i), "pv_estimate": 1.0} for i in range(4)
    ]
    hass.states.async_set(SOLCAST_TOMORROW, "4", {"detailedForecast": half_hours})
    entry = await _setup(hass, fake_sets, freezer, (1, 0), price_entity=PRICE, solar_forecast_entity=SOLCAST_TOMORROW)
    writes = len(fake_sets.writes)
    await _tick(hass, freezer, 10)

    action = hass.states.get("sensor.zephyr_plan_action")
    assert action is not None
    assert action.state in ("charge", "hold", "deliver")
    assert action.attributes["code"] in ("L", "H", "N")
    assert action.attributes["shadow"] is True
    assert len(action.attributes["timeline"]) == 23 * 4 + 96  # 01:00 today to the end of tomorrow
    assert hass.states.get("sensor.zephyr_plan_state").state == "active"
    reason = hass.states.get("sensor.zephyr_plan_reason").state
    assert reason and reason != "unknown"
    assert float(hass.states.get("sensor.zephyr_planned_grid_charge").state) >= 0
    assert hass.states.get("sensor.zephyr_planned_export").state == "0.0"
    assert hass.states.get("sensor.zephyr_plan_calculated_at").state not in ("unknown", "unavailable")
    # Shadow: the plan writes nothing to the set.
    assert len(fake_sets.writes) == writes

    diag = await async_get_config_entry_diagnostics(hass, entry)
    planner = diag["planner"]
    assert planner["settings"]["wear_cost"] == 0.01  # B39 (0.03 until 0.8.107)
    assert planner["inputs"]["solar_source"] == "forecast"
    assert planner["inputs"]["solar_entities"] == [SOLCAST_TOMORROW, SOLCAST_TODAY]
    assert planner["outcome"]["state"] == "active"
    assert len(planner["snapshots"]) == 1
    noon_tomorrow = dt_util.start_of_local_day() + timedelta(days=1, hours=12)
    noon = [row for row in planner["timeline"] if datetime.fromisoformat(row["start"]) == noon_tomorrow]
    assert noon and noon[0]["solar"] == pytest.approx(0.25)

    # The cost log gets the plan of the quarter (B38).
    await _tick(hass, freezer, 900)
    costs = entry.runtime_data.costs
    record = costs.current[-1]
    assert record["start"] == dt_util.as_utc(datetime(2026, 11, 26, 1, 0, tzinfo=dt_util.get_default_time_zone())).isoformat()
    assert record["plan_action"] in ("L", "H", "N")
    assert isinstance(record["plan_cost"], float)


async def test_pt8_start_without_prices_then_plan(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """The price sensor is not there yet: No prices (N), no error; a plan within a minute once it comes."""
    await _setup(hass, fake_sets, freezer, (14, 3), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_plan_state").state == "no_prices"
    assert hass.states.get("sensor.zephyr_plan_action").state == "deliver"
    assert hass.states.get("sensor.zephyr_plan_reason").state.startswith("No price for this quarter")
    assert ir.async_get(hass).async_get_issue(DOMAIN, "price_format") is None
    _set_prices(hass)
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.zephyr_plan_state").state == "active"


async def test_pt1_prices_of_yesterday_after_midnight(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """At 00:30 the source still shows yesterday as 'today': No prices, never a plan on old prices."""
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, 0, 30, 0, tzinfo=dt_util.get_default_time_zone()))
    _set_prices(hass, today=-1, tomorrow=False)
    await _setup(hass, fake_sets, freezer, (0, 30), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_plan_state").state == "no_prices"
    since = hass.states.get("sensor.zephyr_plan_state").attributes["no_prices_since"]
    # The source moves on: the next minute check plans again; "since" stayed put meanwhile.
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.zephyr_plan_state").attributes["no_prices_since"] == since
    _set_prices(hass)
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.zephyr_plan_state").state == "active"


async def test_pt5_unreadable_prices_raise_a_repair(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    hass.states.async_set(PRICE, "0.23", {"prices": [0.1, 0.2]})
    await _setup(hass, fake_sets, freezer, (10, 0), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_plan_state").state == "no_prices"
    # Not at once: at a restart HA's own Nord Pool is readable only once it has loaded.
    assert ir.async_get(hass).async_get_issue(DOMAIN, "price_format") is None
    await _tick(hass, freezer, 11 * 60)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "price_format") is not None
    _set_prices(hass)
    await _tick(hass, freezer, 5)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "price_format") is None


async def test_pt5_prices_readable_after_a_restart_raise_no_repair(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """The price sensor has a value before its prices can be read (Nord Pool still loading): no repair."""
    hass.states.async_set(PRICE, "0.23", {})
    await _setup(hass, fake_sets, freezer, (10, 0), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    await _tick(hass, freezer, 3 * 60)
    _set_prices(hass)
    await _tick(hass, freezer, 60)
    await _tick(hass, freezer, 10 * 60)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "price_format") is None


async def test_pt11_no_price_sensor_no_plan_entities(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, fake_sets, freezer, (10, 0))
    await _tick(hass, freezer, 10)
    assert entry.runtime_data.planner is None
    assert hass.states.get("sensor.zephyr_plan_action") is None


async def test_profile_learns_from_the_cost_log(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """A whole hour of cost quarters becomes one hour in the profile (without a solar counter: no solar)."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 59), price_entity=PRICE)
    planner = entry.runtime_data.planner
    assert planner.profile.mean_count == 0
    await _tick(hass, freezer, 60 + 3600)  # 10:00-11:00 complete
    assert planner.profile.mean_count == 1
    # House: 300 W import + 760 W from the battery ≈ 1.06 kWh in the hour.
    assert planner.profile.mean == pytest.approx(1.06, abs=0.03)


async def test_mode_dynamic_forecasting_follows_the_plan_in_shadow(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """The mode exists only with a price sensor; in shadow mode the engine follows the plan, nothing is sent."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (1, 0), price_entity=PRICE)
    options = hass.states.get("select.zephyr_mode").attributes["options"]
    assert "dynamic_forecasting" in options
    fake_sets.answers["10.0.0.10"]["properties"]["electricLevel"] = 15  # nearly empty before the cheap night
    await _tick(hass, freezer, 10)
    writes = len(fake_sets.writes)
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.zephyr_mode", "option": "dynamic_forecasting"}, blocking=True
    )
    await _tick(hass, freezer, 10, step=1)
    assert hass.states.get("select.zephyr_mode").state == "dynamic_forecasting"
    plan = hass.states.get("sensor.zephyr_plan_action").attributes["code"]
    control = entry.runtime_data.control
    assert control.runtime.planner.action_at(dt_util.utcnow()).value == plan
    result = control.result
    # Cheap night, expensive evening: charge from the grid at full power.
    assert plan == "L"
    assert result.reason.code.value == "plan_charge"
    assert result.setpoint == 2400
    assert hass.states.get("sensor.zephyr_action").state == "charge"
    assert len(fake_sets.writes) == writes  # shadow: nothing sent


async def test_no_forecast_mode_without_price_sensor(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    await _setup(hass, fake_sets, freezer, (10, 0))
    assert "dynamic_forecasting" not in hass.states.get("select.zephyr_mode").attributes["options"]


async def test_profile_first_fill_from_the_recorder(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With meter counters the profile starts from the recorder's hourly statistics, not from a few night hours."""
    from custom_components.zephyr import planner_runner

    imp, exp, solar = "sensor.meter_import", "sensor.meter_export", "sensor.solar_energy"
    asked: list[list[str]] = []

    async def fake_stats(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
        asked.append(ids)
        rows: dict[str, list[dict[str, Any]]] = {i: [] for i in ids}
        t = start
        while t < end:
            local = dt_util.as_local(t)
            evening = 17 <= local.hour < 22
            ts = dt_util.as_utc(t).timestamp()
            rows[imp].append({"start": ts, "change": 0.2 if evening else 0.3})
            rows[exp].append({"start": ts, "change": 0.0})
            rows[solar].append({"start": ts, "change": 0.0})
            rows["sensor.zephyr_power"].append({"start": ts, "mean": -1000.0 if evening else 0.0})
            t += timedelta(hours=1)
        return rows

    monkeypatch.setattr(planner_runner, "hourly_statistics", fake_stats)
    hass.config.components.add("recorder")
    _set_prices(hass)
    entry = await _setup(
        hass,
        fake_sets,
        freezer,
        (7, 30),
        price_entity=PRICE,
        cost_import_counters=[imp],
        cost_export_counters=[exp],
        solar_energy_entities=[solar],
    )
    planner = entry.runtime_data.planner
    assert asked and set(asked[-1]) == {imp, exp, solar, "sensor.zephyr_power"}
    assert planner.profile_source.startswith("recorder")
    assert planner.profile.expected("workday", 18) == pytest.approx(1.2)
    assert planner.profile.expected("workday", 3) == pytest.approx(0.3)
    await _tick(hass, freezer, 10)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["planner"]["inputs"]["profile_source"].startswith("recorder")


def _fake_stats_factory(asked: list[list[str]], battery: bool = True, gate: Any = None) -> Any:
    imp, exp, solar = "sensor.meter_import", "sensor.meter_export", "sensor.solar_energy"

    async def fake_stats(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
        asked.append(ids)
        if gate is not None:
            await gate.wait()
        rows: dict[str, list[dict[str, Any]]] = {i: [] for i in ids}
        t = start
        while t < end:
            ts = dt_util.as_utc(t).timestamp()
            rows[imp].append({"start": ts, "change": 0.3})
            rows[exp].append({"start": ts, "change": 0.0})
            rows[solar].append({"start": ts, "change": 0.0})
            if battery:
                rows["sensor.zephyr_power"].append({"start": ts, "mean": 0.0})
            t += timedelta(hours=1)
        return rows

    return fake_stats


COUNTERS = {
    "cost_import_counters": ["sensor.meter_import"],
    "cost_export_counters": ["sensor.meter_export"],
    "solar_energy_entities": ["sensor.solar_energy"],
}


async def test_setup_does_not_wait_for_a_slow_recorder(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """OPDRACHT-snelle-opstart §1: the fill runs in the background; the setup is done before it."""
    import asyncio

    from custom_components.zephyr import planner_runner

    asked: list[list[str]] = []
    gate = asyncio.Event()
    monkeypatch.setattr(planner_runner, "hourly_statistics", _fake_stats_factory(asked, gate=gate))
    hass.config.components.add("recorder")
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (7, 30), price_entity=PRICE, **COUNTERS)
    planner = entry.runtime_data.planner
    assert asked and planner.profile_source == "none"  # asked, still waiting: the setup did not
    assert "planner" in entry.runtime_data.setup and "total" in entry.runtime_data.setup
    gate.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert planner.profile_source.startswith("recorder")
    assert planner.profile_fill["hours"] >= 24 and planner.profile_fill["reason"] is None
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert set(diag["setup"]) >= {"sets", "prices", "planner", "costs", "appliances", "total"}
    assert "inputs" not in diag["planner"]["profile_fill"]  # B18: no entities


async def test_no_battery_history_is_not_tried_again_at_every_reload(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """§2, §5: without the battery's statistics the fill says why, and the same inputs wait 24 h."""
    from custom_components.zephyr import planner_runner

    asked: list[list[str]] = []
    monkeypatch.setattr(planner_runner, "hourly_statistics", _fake_stats_factory(asked, battery=False))
    hass.config.components.add("recorder")
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (7, 30), price_entity=PRICE, **COUNTERS)
    await hass.async_block_till_done(wait_background_tasks=True)
    planner = entry.runtime_data.planner
    assert len(asked) == 1
    assert planner.profile_fill["hours"] == 0 and planner.profile_fill["reason"] == "no_battery_history"
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["planner"]["profile_fill"]["reason"] == "no_battery_history"

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(asked) == 1  # same inputs, less than 24 h ago: no query

    freezer.tick(timedelta(hours=25))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(asked) == 2


async def test_full_profile_is_not_filled_at_a_reload(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression: a stored profile of ≥ 48 hours is kept; a reload does not ask the recorder."""
    from custom_components.zephyr import planner_runner

    asked: list[list[str]] = []
    monkeypatch.setattr(planner_runner, "hourly_statistics", _fake_stats_factory(asked))
    hass.config.components.add("recorder")
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (7, 30), price_entity=PRICE, **COUNTERS)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(asked) == 1 and entry.runtime_data.planner.profile.mean_count >= planner_runner.FILL_BELOW_HOURS
    freezer.tick(timedelta(hours=25))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(asked) == 1


async def test_pt2_pt6_pt12_night_with_price_reserve(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    """22:00–03:00: the source does not move on at midnight and then goes empty; ZEPHYR plans on the
    saved prices (Price reserve), also after a restart, and is back on the source as soon as it is."""
    entry = await _setup(hass, fake_sets, freezer, (22, 0), price_entity=PRICE)
    _set_prices(hass)
    await _tick(hass, freezer, 10)
    assert hass.states.get("sensor.zephyr_plan_state").state == "active"
    planner = entry.runtime_data.planner
    assert len(planner.reserve) >= 24

    # 23:59 the source drops tomorrow and keeps "today" = yesterday after midnight (PT1/PT12).
    await _tick(hass, freezer, 2 * 3600 - 60, step=30)
    _set_prices(hass, tomorrow=False)
    await _tick(hass, freezer, 60 + 600, step=30)
    assert hass.states.get("sensor.zephyr_plan_state").state == "price_reserve"
    assert hass.states.get("sensor.zephyr_plan_reason").state.startswith("Saved prices")
    assert hass.states.get("sensor.zephyr_plan_action").attributes["timeline"]

    # The source goes empty (PT2) and HA restarts (PT6): the reserve comes from the storage.
    hass.states.async_set(PRICE, "unavailable", {})
    await _tick(hass, freezer, 30)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 20)
    assert hass.states.get("sensor.zephyr_plan_state").state == "price_reserve"
    assert entry.runtime_data.planner.inputs["price_source"] == "reserve"

    # 00:45: the source has today's prices again → plan on the source within a minute.
    _set_prices(hass, tomorrow=False)  # start_of_local_day is now the new day
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.zephyr_plan_state").state == "active"
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["planner"]["snapshots"]
    assert not [r for r in caplog.records if r.levelname in ("ERROR", "CRITICAL") and "zephyr" in r.name]


async def test_b41_profile_without_the_air_conditioner(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B41: the first fill takes the air conditioner out of the house while it was heating; it is learned apart."""
    from custom_components.zephyr import planner_runner

    imp, exp, airco, climate = "sensor.meter_import", "sensor.meter_export", "sensor.airco_energy", "climate.airco"

    async def fake_stats(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
        rows: dict[str, list[dict[str, Any]]] = {i: [] for i in ids}
        t = start
        while t < end:
            midday = 11 <= dt_util.as_local(t).hour < 15
            ts = dt_util.as_utc(t).timestamp()
            rows[imp].append({"start": ts, "change": 2.2 if midday else 0.3})
            rows[exp].append({"start": ts, "change": 0.0})
            rows[airco].append({"start": ts, "change": 1.8 if midday else 0.0})
            rows["sensor.zephyr_power"].append({"start": ts, "mean": 0.0})
            t += timedelta(hours=1)
        return rows

    async def fake_climate(hass: HomeAssistant, start: datetime, end: datetime, entity: str) -> list[tuple[datetime, str | None]]:
        assert entity == climate
        return [(start, "heat")]

    monkeypatch.setattr(planner_runner, "hourly_statistics", fake_stats)
    monkeypatch.setattr(planner_runner, "climate_history", fake_climate)
    hass.config.components.add("recorder")
    _set_prices(hass)
    entry = await _setup(
        hass,
        fake_sets,
        freezer,
        (7, 30),
        price_entity=PRICE,
        cost_import_counters=[imp],
        cost_export_counters=[exp],
        excluded_energy_entity=airco,
        excluded_climate_entity=climate,
    )
    planner = entry.runtime_data.planner
    assert planner.profile.expected("workday", 12) == pytest.approx(0.4)  # 2.2 − 1.8
    assert planner.excluded_profile.expected("workday", 12) == pytest.approx(1.8)
    assert planner.excluded_profile.expected("workday", 3) == pytest.approx(0.0)

    # Live: a cost hour with 0.45 kWh air conditioner per quarter is learned without it.
    start = datetime(2026, 11, 26, 12, 0, tzinfo=dt_util.get_default_time_zone())
    for q in range(4):
        planner.quarter_closed(start + timedelta(minutes=15 * q), {"complete": True, "house_kwh": 0.55, "excluded_kwh": 0.45}, True)
    assert planner.profile.recent[-1][0] == pytest.approx(0.4)
    assert planner.excluded_profile.recent[-1][0] == pytest.approx(1.8)

    await _tick(hass, freezer, 10)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["planner"]["excluded_profile"] is not None
    assert all("excluded" in q for q in diag["planner"]["timeline"])

    # The screen Diagnose shows the same profile per hour, the air conditioner apart.
    from custom_components.zephyr.websocket_api import events_view

    profile = events_view(entry)["profile"]
    assert profile["source"] == planner.profile_source and profile["hours"] == planner.profile.mean_count
    assert profile["workday"]["house"][12] == pytest.approx(0.4, abs=0.01)
    assert profile["workday"]["airco"][12] == pytest.approx(1.8, abs=0.01)
    assert (profile["workday"]["min_count"], profile["weekend"]["min_count"]) == (3, 2)
    assert len(profile["weekend"]["counts"]) == 24


async def test_b41_existing_profile_is_filled_again_when_the_air_conditioner_is_added(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A profile learned with the air conditioner in it (64 h) is replaced once the counter is set."""
    from custom_components.zephyr import planner_runner

    imp, exp, airco = "sensor.meter_import", "sensor.meter_export", "sensor.airco_energy"

    async def fake_stats(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
        rows: dict[str, list[dict[str, Any]]] = {i: [] for i in ids}
        t = start
        while t < end:
            ts = dt_util.as_utc(t).timestamp()
            rows[imp].append({"start": ts, "change": 2.0})
            rows[exp].append({"start": ts, "change": 0.0})
            if airco in rows:
                rows[airco].append({"start": ts, "change": 1.5})
            rows["sensor.zephyr_power"].append({"start": ts, "mean": 0.0})
            t += timedelta(hours=1)
        return rows

    monkeypatch.setattr(planner_runner, "hourly_statistics", fake_stats)
    hass.config.components.add("recorder")
    _set_prices(hass)
    options = {"price_entity": PRICE, "cost_import_counters": [imp], "cost_export_counters": [exp]}
    entry = await _setup(hass, fake_sets, freezer, (7, 30), **options)
    planner = entry.runtime_data.planner
    assert planner.profile.mean_count >= 48 and planner.profile.expected("workday", 12) == pytest.approx(2.0)
    await planner._store.async_save(planner._data())  # as after a day of running

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(result["flow_id"], {"p1_entity": P1, **options, "excluded_energy_entity": airco})
    await hass.async_block_till_done()
    planner = entry.runtime_data.planner
    assert planner.profile.expected("workday", 12) == pytest.approx(0.5)  # without a climate entity: always aside
    assert planner.excluded_profile.expected("workday", 12) == pytest.approx(1.5)


async def test_actions_recalculate_get_plan_and_reset_profile(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    from homeassistant.exceptions import ServiceValidationError

    from custom_components.zephyr import planner_runner

    imp, exp = "sensor.meter_import", "sensor.meter_export"

    async def fake_stats(hass: HomeAssistant, start: datetime, end: datetime, ids: list[str]) -> dict[str, list[dict[str, Any]]]:
        rows: dict[str, list[dict[str, Any]]] = {i: [] for i in ids}
        t = start
        while t < end:
            ts = dt_util.as_utc(t).timestamp()
            rows[imp].append({"start": ts, "change": 0.4})
            rows[exp].append({"start": ts, "change": 0.0})
            rows["sensor.zephyr_power"].append({"start": ts, "mean": 0.0})
            t += timedelta(hours=1)
        return rows

    monkeypatch.setattr(planner_runner, "hourly_statistics", fake_stats)
    hass.config.components.add("recorder")
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (7, 30), price_entity=PRICE, cost_import_counters=[imp], cost_export_counters=[exp])
    await _tick(hass, freezer, 10)
    planner = entry.runtime_data.planner

    api = await hass.services.async_call(DOMAIN, "get_api", {}, blocking=True, return_response=True)
    assert api["api_version"] == 1 and "plan_appliance" in api["features"] and "appliance_start_event" in api["features"]
    assert api["zephyr_version"]  # the manifest's version
    plan = await hass.services.async_call(DOMAIN, "get_plan", {}, blocking=True, return_response=True)
    assert plan["state"] == "active" and plan["blocks"] and len(plan["timeline"]) > 40

    first = planner.outcome.calculated_at
    freezer.tick(timedelta(seconds=30))
    await hass.services.async_call(DOMAIN, "recalculate", {}, blocking=True)
    await hass.async_block_till_done()
    assert planner.outcome.calculated_at > first

    planner.profile.learn("workday", 12, 5.0)
    result = await hass.services.async_call(DOMAIN, "reset_profile", {}, blocking=True, return_response=True)
    assert result["profile_source"].startswith("recorder")
    assert planner.profile.expected("workday", 12) == pytest.approx(0.4)
    result = await hass.services.async_call(DOMAIN, "reset_profile", {"refill": False}, blocking=True, return_response=True)
    assert result == {"profile_source": "none", "hours": 0}

    await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "recalculate", {}, blocking=True)


async def test_holidays_from_workday_count_as_weekend(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    from homeassistant.core import ServiceCall, SupportsResponse

    asked: list[str] = []

    async def check_date(call: ServiceCall) -> dict[str, Any]:
        day = call.data["check_date"]
        asked.append(str(day))
        return {call.data["entity_id"]: {"workday": str(day) != "2026-11-27"}}  # tomorrow a holiday

    hass.services.async_register("workday", "check_date", check_date, supports_response=SupportsResponse.ONLY)
    hass.states.async_set("binary_sensor.workday_sensor", "on")
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE, workday_entity="binary_sensor.workday_sensor")
    await _tick(hass, freezer, 10)
    planner = entry.runtime_data.planner
    assert {"2026-11-26", "2026-11-27"} <= set(asked)
    assert planner.inputs["day_types"]["2026-11-26"] == "workday"
    assert planner.inputs["day_types"]["2026-11-27"] == "weekend"
    # Learning on that day goes into the weekend profile.
    holiday = datetime(2026, 11, 27, 10, tzinfo=dt_util.get_default_time_zone())
    for q in range(4):
        planner.quarter_closed(holiday + timedelta(minutes=15 * q), {"complete": True, "house_kwh": 0.5}, False)
    assert planner.profile.counts["weekend"][10] == 1 and planner.profile.counts["workday"][10] == 0


async def test_day_ahead_plan_in_the_cost_log(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Plan against reality: the last plan of the day before travels with each quarter of the day."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (14, 0), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    planner = entry.runtime_data.planner
    tz = dt_util.get_default_time_zone()
    ahead = planner.ahead["2026-11-27"]
    first = datetime(2026, 11, 27, 0, 0, tzinfo=tz)
    key = dt_util.as_utc(first).isoformat()
    assert len(ahead) == 96 and set(ahead[key]) >= {"load", "solar", "import", "export", "cost", "soc"}
    assert "2026-11-26" not in planner.ahead  # no plan yesterday
    fields = planner.quarter_closed(first, {"complete": True, "house_kwh": 0.3}, False)
    assert fields["ahead_load_kwh"] == ahead[key]["load"] and fields["ahead_soc"] == ahead[key]["soc"]
    assert "ahead_load_kwh" not in planner.quarter_closed(first - timedelta(minutes=15), {"complete": True}, False)


async def test_why_a_quarter_changed(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Each quarter keeps why the last plan that changed its action ran (start, prices, ...)."""
    _set_prices(hass, tomorrow=False)
    entry = await _setup(hass, fake_sets, freezer, (14, 0), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    planner = entry.runtime_data.planner
    before = dict(planner._last_actions)
    assert before and set(planner.changed_by.values()) == {"start"}
    # Tomorrow's prices arrive, the other way round: the plan changes because of the prices.
    flipped = list(reversed(DAY))
    hass.states.async_set(PRICE, "0.1", {"raw_today": _raw(0, DAY), "raw_tomorrow": _raw(1, flipped), "unit": "kWh"})
    await _tick(hass, freezer, 10)
    changed = [k for k, a in planner._last_actions.items() if before.get(k) not in (None, a)]
    assert changed and {planner.changed_by[k] for k in changed} == {"prices"}
    # A quarter changed by that plan carries the reason into the cost log.
    key = changed[0]
    planner.by_quarter[key] = (planner._last_actions[key], 0.0, None)
    fields = planner.quarter_closed(datetime.fromisoformat(key), {"complete": True, "house_kwh": 0.3}, False)
    assert fields["plan_changed_why"] == "prices"


async def test_plan_check_websocket(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any) -> None:
    client = await hass_ws_client(hass)
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (14, 0), price_entity=PRICE)
    costs = entry.runtime_data.costs
    record = {"complete": True, "house_kwh": 0.5, "solar_kwh": 0.0, "cost": 0.1, "import_kwh": 0.5, "soc": 30.0}
    from custom_components.zephyr.core.costs import add_to_day

    add_to_day(costs.days.setdefault("2026-11-25", {}), {**record, "ahead_load_kwh": 0.4, "ahead_cost": 0.08, "ahead_soc": 32.0})
    await client.send_json({"id": 1, "type": "zephyr/plan_check", "days": 7})
    msg = await client.receive_json()
    assert msg["success"], msg
    day = msg["result"]["days"][0]
    assert day["date"] == "2026-11-25" and day["load"]["diff"] == pytest.approx(0.1)
    assert msg["result"]["summary"]["cost"]["actual"] == pytest.approx(0.1)


async def test_stroom_websocket(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, hass_ws_client: Any) -> None:
    """Screen Stroom: routes of today's quarters and the zero score of the controller."""
    client = await hass_ws_client(hass)
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (14, 0), price_entity=PRICE)
    await _tick(hass, freezer, 5)
    costs = entry.runtime_data.costs
    tz = dt_util.get_default_time_zone()
    start = dt_util.as_utc(datetime(2026, 11, 26, 13, 0, tzinfo=tz)).isoformat()
    costs.current.append({"start": start, "solar_kwh": 0.4, "house_kwh": 0.3, "charge_kwh": 0.1, "buy": 0.2})
    await client.send_json({"id": 1, "type": "zephyr/stroom"})
    msg = await client.receive_json()
    assert msg["success"], msg
    result = msg["result"]
    assert result["today"]["routes"]["solar_house"] == pytest.approx(0.3)
    assert result["today"]["routes"]["solar_battery"] == pytest.approx(0.1)
    assert result["zero"]["date"] == "2026-11-26" and len(result["zero"]["buckets"]) == 288
    assert result["live"] is False and result["zero"]["steering_s"] == 0  # shadow mode does not steer
    assert result["regulation"]["window_s"] == 600 and isinstance(result["regulation"]["samples"], list)


async def test_planner_memory_survives_a_restart_across_a_quarter(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    # 28-11: at a start the cost log closes the quarter the restart interrupted and the planner
    # learns from it before it loaded its store; the pending save then was what it loaded (an
    # empty planner): the calibration count, profile, reserve and expectations were lost.
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _tick(hass, freezer, 60)
    first = entry.runtime_data.planner.calibration.last_full
    mean_count = entry.runtime_data.planner.profile.mean_count
    assert first is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    freezer.tick(timedelta(minutes=20))
    from custom_components.zephyr.planner_runner import PlanRunner

    original = PlanRunner.async_start

    async def save_first(self: Any) -> Any:  # what a plan run asked for during the start does
        save = getattr(self, "_save", None)
        save(10) if save is not None else self._store.async_delay_save(self._data, 10)
        return await original(self)

    with patch.object(PlanRunner, "async_start", save_first):
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    planner = entry.runtime_data.planner
    assert planner.calibration.last_full == first
    assert planner.profile.mean_count >= mean_count


JEROEN = "sensor.jeroen_nl_stroomprijs"


def _jeroen_all_in(market: float) -> float:
    return round((market + 0.02 + 0.1108) * 1.21, 5)


def _jeroen(hass: HomeAssistant, first: datetime, quarters: int, made: datetime) -> None:
    """A made-up ha-jeroen-nl sensor (the real forecast stays private, see the core tests)."""
    rows = []
    t = first
    for _ in range(quarters):
        peak = 0.45 if 7 <= dt_util.as_local(t).hour < 9 else 0.20
        # As ha-jeroen-nl does it: market bare, price, low and high all-in with its own tariff.
        rows.append(
            {
                "start": t.isoformat(),
                "end": (t + timedelta(minutes=15)).isoformat(),
                "price": _jeroen_all_in(peak),
                "market": peak,
                "low": _jeroen_all_in(peak - 0.03),
                "high": _jeroen_all_in(peak + 0.05),
                "forecast": True,
            }
        )
        t += timedelta(minutes=15)
    hass.states.async_set(JEROEN, "0.36", {"prices": rows, "forecast_made": made.isoformat(), "unit_of_measurement": "€/kWh"})


async def test_price_forecast_indicative(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # OPDRACHT-prijsvoorspelling-jeroen: indicative leaves the plan's actions as they are; the
    # diagnostics compare, keep summaries only, and one run a day is kept for the backtest.
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    await _tick(hass, freezer, 70)
    planner = entry.runtime_data.planner
    without = planner.outcome
    assert without is not None
    known_end = local_midnight(2, dt_util.utcnow(), dt_util.get_default_time_zone()).astimezone(dt_util.UTC)
    _jeroen(hass, known_end, 2 * 96, dt_util.utcnow() - timedelta(hours=5))
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_entity": P1, "price_entity": PRICE, "price_forecast_entity": JEROEN}
    )
    await hass.async_block_till_done()
    await _tick(hass, freezer, 70)
    planner = entry.runtime_data.planner
    assert planner.outcome is not None and planner.outcome.action is without.action
    assert planner.outcome.slots[-1].start < known_end  # the plan itself does not use the forecast
    diag = await async_get_config_entry_diagnostics(hass, entry)
    forecast = diag["planner"]["price_forecast"]
    assert forecast["mode"] == "indicative" and forecast["used_slots"] == 96 and forecast["reason"] is None
    assert forecast["compare"] is not None and forecast["runs_stored"] == 1
    assert "slots" not in forecast  # no raw series in the diagnostics
    view = planner.view()
    assert view["price_forecast"]["source"]["name"] == "jeroen.nl" and len(view["price_forecast"]["slots"]) == 96
    # OPDRACHT-band-prijsverwachting: the band around the expected price, bare like market.
    for slot in view["price_forecast"]["slots"]:
        assert slot["buy_low"] <= slot["buy"] <= slot["buy_high"]
        assert slot["low"] == pytest.approx(slot["market"] - 0.03, abs=1e-4)
        assert slot["high"] == pytest.approx(slot["market"] + 0.05, abs=1e-4)
    # OPDRACHT-prijsverwachting §2.6: the run's age for the chart, no alignment while the option is off.
    assert view["price_forecast"]["made"] is not None and view["price_forecast"]["run_age_h"] > 5
    assert view["price_forecast"]["anchor"] is None
    panel = planner.forecast_panel()
    assert set(panel["sources"]) == {"jeroen", "dyntarnl", "epex"} and panel["sources"]["jeroen"]["runs"] == 1
    assert panel["sources"]["epex"]["on"] is False and panel["sources"]["epex"]["runs"] == 0
    assert panel["anchor_on"] is False and "slots" not in panel["sources"]["jeroen"]

    hass.states.async_set(JEROEN, "0.36", {"unit_of_measurement": "€/kWh"})  # a value, but nothing to read
    await _tick(hass, freezer, 70)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "price_forecast_format") is not None


async def test_price_forecast_taken_into_account(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # 28-11: plan with the forecast's trend (mostly the day after tomorrow).
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (15, 0), price_entity=PRICE)
    known_end = local_midnight(2, dt_util.utcnow(), dt_util.get_default_time_zone()).astimezone(dt_util.UTC)
    _jeroen(hass, known_end, 2 * 96, dt_util.utcnow() - timedelta(hours=10))
    result = await hass.config_entries.options.async_init(entry.entry_id)
    options = {"p1_entity": P1, "price_entity": PRICE, "price_forecast_entity": JEROEN, "price_forecast_mode": "use"}
    await hass.config_entries.options.async_configure(result["flow_id"], options)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 70)
    outcome = entry.runtime_data.planner.outcome
    assert outcome is not None and outcome.slots[-1].start >= known_end  # the day after tomorrow is in the plan
    assert all(s.indicative for s in outcome.slots if s.start >= known_end)  # but not in the totals
    diag = await async_get_config_entry_diagnostics(hass, entry)
    late = [q for q in diag["planner"]["timeline"] if q["start"] >= known_end.isoformat()]
    assert late and all(q["buy"] is None for q in late)  # forecast prices stay private


DYNTARNL = "sensor.dyntarnl_e_market_now"


def _dyntarnl_service(hass: HomeAssistant, first: datetime, quarters: int) -> list[dict[str, Any]]:
    """A made-up DynTarNL action with the shape of its answer (4-12): forecast records with ``price_raw``."""
    from homeassistant.core import ServiceCall, SupportsResponse

    calls: list[dict[str, Any]] = []
    records = []
    t = first
    for _ in range(quarters):
        peak = 0.40 if 7 <= dt_util.as_local(t).hour < 9 else 0.22
        records.append(
            {
                "start": t.isoformat(),
                "end": (t + timedelta(minutes=15)).isoformat(),
                "price_raw": peak,
                "price_allin": peak,
                "source": "forecast",
                "spread_min": peak - 0.02,
                "spread_max": peak + 0.03,
                "n_sources": 2,
                "fetched_at": (dt_util.utcnow() - timedelta(hours=1)).isoformat(),
            }
        )
        t += timedelta(minutes=15)

    async def get_prices(call: ServiceCall) -> dict[str, Any]:
        calls.append(dict(call.data))
        return {"energy": "electricity", "forecast_enabled": True, "records": records}

    hass.services.async_register("dyntarnl", "get_prices", get_prices, supports_response=SupportsResponse.ONLY)
    return calls


async def test_price_forecast_from_dyntarnl(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """4-12: a DynTarNL sensor as the forecast entity: ZEPHYR asks its action and uses its forecast."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 0), price_entity=PRICE)
    known_end = local_midnight(2, dt_util.utcnow(), dt_util.get_default_time_zone()).astimezone(dt_util.UTC)
    calls = _dyntarnl_service(hass, known_end, 2 * 96)
    hass.states.async_set(DYNTARNL, "0.29", {"unit_of_measurement": "€/kWh"})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {"p1_entity": P1, "price_entity": PRICE, "price_forecast_entity": DYNTARNL}
    )
    await hass.async_block_till_done()
    planner = entry.runtime_data.planner
    await planner.price_forecast.async_refresh_dyntarnl()
    assert calls == [{"energy": "electricity"}]
    await _tick(hass, freezer, 70)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    forecast = diag["planner"]["price_forecast"]
    assert forecast["uses_dyntarnl"] is True and forecast["used_slots"] == 96 and forecast["reason"] is None
    assert forecast["dyntarnl"]["slots"] == 2 * 96 and forecast["dyntarnl"]["runs_stored"] == 1
    assert forecast["runs_stored"] == 0  # the jeroen.nl runs are its own
    view = planner.view()
    assert view["price_forecast"]["source"]["name"] == "DynTarNL"
    assert view["price_forecast"]["slots"][0]["low"] == pytest.approx(view["price_forecast"]["slots"][0]["market"] - 0.02)


async def test_which_forecast_was_better(hass: HomeAssistant) -> None:
    """4-12: jeroen.nl and DynTarNL on the same quarters against the real prices, per day ahead."""
    from custom_components.zephyr.price_forecast_source import PriceForecastSource

    source = PriceForecastSource(hass, "test", {})
    today = dt_util.now().date()
    run_day = (today - timedelta(days=2)).isoformat()
    first = dt_util.start_of_local_day(today - timedelta(days=1)).astimezone(dt_util.UTC)
    starts = [(first + timedelta(minutes=15 * i)).isoformat() for i in range(8)]
    source.runs = [{"day": run_day, "slots": [[s, 0.30, 0.30, 0.30] for s in starts]}]
    source.dyntarnl_runs = [{"day": run_day, "slots": [[s, 0.22, 0.22, 0.22] for s in starts[:6]]}]
    out = source.compare_sources(lambda moment: 0.20)
    assert out is not None and out["days"] == 1
    assert out["per_day_ahead"]["1"]["quarters"] == 6  # only quarters both forecast
    assert out["jeroen_mean_error"] == pytest.approx(0.10) and out["dyntarnl_mean_error"] == pytest.approx(0.02)
    assert out["better"] == "dyntarnl" and out["per_day_ahead"]["1"]["dyntarnl_closer"] == 1.0
    assert out["per_day_ahead"]["1"]["jeroen_bias"] == pytest.approx(0.10)
    source.dyntarnl_runs = []
    assert source.compare_sources(lambda moment: 0.20) is None


async def test_all_forecasts_side_by_side(hass: HomeAssistant) -> None:
    """7-12: EpexPredictor next to jeroen.nl and DynTarNL, on the quarters all three forecast."""
    from custom_components.zephyr.price_forecast_source import PriceForecastSource

    source = PriceForecastSource(hass, "test", {})
    today = dt_util.now().date()
    run_day = (today - timedelta(days=2)).isoformat()
    first = dt_util.start_of_local_day(today - timedelta(days=1)).astimezone(dt_util.UTC)
    starts = [(first + timedelta(minutes=15 * i)).isoformat() for i in range(8)]
    source.runs = [{"day": run_day, "slots": [[s, 0.30, 0.30, 0.30] for s in starts]}]
    source.dyntarnl_runs = [{"day": run_day, "slots": [[s, 0.22, 0.22, 0.22] for s in starts[:6]]}]
    assert source.compare_all(lambda moment: 0.20)["sources"] == ["dyntarnl", "jeroen"]
    source.epex_runs = [{"day": run_day, "slots": [[s, 0.21, 0.21, 0.21] for s in starts[1:]]}]
    out = source.compare_all(lambda moment: 0.20)
    assert out is not None and out["sources"] == ["dyntarnl", "epex", "jeroen"]
    assert out["per_day_ahead"]["1"]["quarters"] == 5  # only quarters all three forecast
    assert out["mean_error"] == {"dyntarnl": pytest.approx(0.02), "epex": pytest.approx(0.01), "jeroen": pytest.approx(0.10)}
    assert out["per_day_ahead"]["1"]["epex"]["bias"] == pytest.approx(0.01)
    assert out["better"] == "epex"
    source.runs = source.dyntarnl_runs = []
    assert source.compare_all(lambda moment: 0.20) is None


async def test_epex_predictor_is_asked_only_when_on(hass: HomeAssistant, aioclient_mock: Any) -> None:
    """7-12: its documented /prices answer; the quarters from knownUntil on are the forecast. Off:
    nothing is asked. A failing service is an error in the diagnosis, nothing more."""
    from custom_components.zephyr.price_forecast_source import EPEX_URL, PriceForecastSource

    first = dt_util.start_of_local_day(dt_util.now().date() + timedelta(days=1)).astimezone(dt_util.UTC)
    known_until = first + timedelta(hours=1)
    prices = [{"startsAt": (first + timedelta(minutes=15 * i)).isoformat(), "total": 0.1 + i / 1000} for i in range(12)]
    aioclient_mock.get(EPEX_URL, json={"prices": prices, "knownUntil": known_until.isoformat()})
    source = PriceForecastSource(hass, "test", {})
    source._on_epex_tick(dt_util.utcnow())
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 0 and source.epex is None
    source.apply_options({"price_forecast_epex": True, "tariff_country": "BE"})
    await source.async_refresh_epex()
    assert aioclient_mock.call_count == 1
    assert dict(aioclient_mock.mock_calls[0][1].query) == {"region": "BE", "unit": "EUR_PER_KWH", "timezone": "UTC"}
    assert source.epex is not None and len(source.epex.slots) == 8 and len(source.epex.published) == 4
    assert source.epex.slots[0].start == known_until and source.epex_error is None
    aioclient_mock.clear_requests()
    aioclient_mock.get(EPEX_URL, status=503)
    await source.async_refresh_epex()
    assert source.epex_error == "http_503" and source.epex is not None


def test_runs_with_an_all_in_band_are_repaired() -> None:
    # Runs kept before 0.8.96 have the band all-in: market stands in for it, the error stays.
    from custom_components.zephyr.price_forecast_source import RUN_VERSION, _repair_run

    old = {"day": "2026-11-28", "made": "x", "slots": [["2026-11-30T07:00:00+00:00", 0.2, 0.39, 0.49], ["s", 0.2, 0.18, 0.26]]}
    fixed = _repair_run(old)
    assert fixed["v"] == RUN_VERSION
    assert fixed["slots"] == [["2026-11-30T07:00:00+00:00", 0.2, 0.2, 0.2], ["s", 0.2, 0.18, 0.26]]
    assert _repair_run(fixed) is fixed


async def test_buffer_not_refilled_melding(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """B37: buffer short, no refill in the plan for 30 minutes in Dynamic Forecasting → repair issue."""
    from types import SimpleNamespace

    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 59), price_entity=PRICE)
    runner = entry.runtime_data.planner
    short = SimpleNamespace(buffer={"kwh": 1.1, "now_kwh": 0.3, "short": True, "refill_at": None, "reason": "no_cheap_moment"})
    registry = ir.async_get(hass)

    runner._check_buffer(short)  # not in Dynamic Forecasting: nothing
    freezer.tick(timedelta(minutes=31))
    runner._check_buffer(short)
    assert registry.async_get_issue(DOMAIN, "buffer_not_refilled") is None and runner.buffer_alert is None

    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.zephyr_mode", "option": "dynamic_forecasting"}, blocking=True
    )
    runner._check_buffer(short)
    assert registry.async_get_issue(DOMAIN, "buffer_not_refilled") is None  # not yet 30 minutes
    freezer.tick(timedelta(minutes=31))
    runner._check_buffer(short)
    issue = registry.async_get_issue(DOMAIN, "buffer_not_refilled")
    assert issue is not None and issue.translation_placeholders == {"now": "0,3", "buffer": "1,1", "short": "0,8"}
    assert runner.buffer_alert["short_kwh"] == 0.8

    # The plan refills it (or it is full again): the melding goes.
    runner._check_buffer(SimpleNamespace(buffer={**short.buffer, "refill_at": "2026-11-30T02:00:00+00:00", "refill_by": "grid"}))
    assert registry.async_get_issue(DOMAIN, "buffer_not_refilled") is None and runner.buffer_alert is None


async def test_reload_during_grid_charging_keeps_the_plan(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Scan #11: right after a reload the plan of before is used until the new one is there."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (1, 0), price_entity=PRICE)
    fake_sets.answers["10.0.0.10"]["properties"]["electricLevel"] = 15
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.zephyr_mode", "option": "dynamic_forecasting"}, blocking=True
    )
    await _tick(hass, freezer, 10, step=1)
    assert entry.runtime_data.control.result.reason.code.value == "plan_charge"
    # The new planner has no plan yet for a while (a slow history fill or calculation).
    with patch("custom_components.zephyr.planner_runner.PlanRunner.async_request"):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        control = entry.runtime_data.control
        assert control.handed_over and entry.runtime_data.planner.outcome is None
        await _tick(hass, freezer, 30, step=1)
        assert entry.runtime_data.planner.outcome is None
        assert control.result.reason.code.value == "plan_charge"  # before: stopped after 10 s, then 2 min pause
    entry.runtime_data.planner.async_request()
    await _tick(hass, freezer, 5, step=1)
    assert entry.runtime_data.planner.outcome is not None  # own plan from now on
    # Not longer than 15 minutes on the old plan.
    entry.runtime_data.planner.outcome = None
    freezer.tick(timedelta(minutes=16))
    assert entry.runtime_data.planner.action_at(dt_util.utcnow()) is None


async def test_cost_log_keeps_the_plan_action_and_what_the_engine_did(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """Scan #10: per quarter the plan's action, the engine's reasons and the time it did something else."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (1, 0), price_entity=PRICE)
    fake_sets.answers["10.0.0.10"]["properties"]["electricLevel"] = 15
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.zephyr_mode", "option": "dynamic_forecasting"}, blocking=True
    )
    await _tick(hass, freezer, 15 * 60, step=10)
    record = entry.runtime_data.costs.current[-1]
    assert record["plan_action"] == "L"
    assert next(iter(record["plan_reasons"])) == "plan_charge"
    assert record["plan_other_s"] < record["plan_seconds"] / 2


async def test_plan_knows_the_calibration_rest(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Scan #9: during the calibration rest the plan does not deliver (the engine blocks it anyway)."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (17, 0), price_entity=PRICE)
    planner = entry.runtime_data.planner
    planner.calibration.resting_since = dt_util.utcnow() - timedelta(minutes=30)  # 1.5 h of rest left
    planner.async_request()
    await _tick(hass, freezer, 10, step=1)
    outcome = planner.outcome
    assert outcome is not None
    assert planner._rest_slots(outcome.slots) in (6, 7)
    assert all(a.value not in ("N", "X") for a in outcome.plan.actions[:6])


async def test_plan_blocks_carry_why_and_notes(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """OPDRACHT-waarom-dit-plan: codes and numbers per block, notes for the plan."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (1, 0), price_entity=PRICE)
    planner = entry.runtime_data.planner
    await _tick(hass, freezer, 10, step=1)
    outcome = planner.outcome
    assert outcome is not None
    assert any(b.why for b in outcome.blocks)
    assert any(n["code"] == "day_saving" for n in outcome.why_notes)
    response = planner.plan_response()
    assert response["why_notes"] == outcome.why_notes
    assert any("why" in b for b in response["blocks"])


async def test_dyntarnl_price_kind_from_its_published_quarters(hass: HomeAssistant) -> None:
    """OPDRACHT-prijsverwachting §2.1: published quarters next to the known price show that its
    price_raw holds the energy tax incl. VAT; the forecast is turned back into the market price."""
    from homeassistant.core import ServiceCall, SupportsResponse

    from custom_components.zephyr.price_forecast_source import PriceForecastSource

    source = PriceForecastSource(hass, "test", {})
    source._loaded = True
    tax = 0.09161 * 1.21
    first = dt_util.start_of_local_day(dt_util.now().date() + timedelta(days=1)).astimezone(dt_util.UTC)
    known = {first + timedelta(minutes=15 * i): 0.20 + 0.01 * i for i in range(8)}
    source._known = dict(known)
    records = [
        {"start": t.isoformat(), "end": (t + timedelta(minutes=15)).isoformat(), "price_raw": m + tax, "source": "published"}
        for t, m in known.items()
    ]
    later = first + timedelta(hours=2)
    records.append(
        {"start": later.isoformat(), "end": (later + timedelta(minutes=15)).isoformat(), "price_raw": 0.30 + tax, "source": "forecast"}
    )

    async def get_prices(call: ServiceCall) -> dict[str, Any]:
        return {"energy": "electricity", "records": records}

    hass.services.async_register("dyntarnl", "get_prices", get_prices, supports_response=SupportsResponse.ONLY)
    await source.async_refresh_dyntarnl()
    assert source.dyntarnl_kind == "with_tax_vat" and source.dyntarnl_kind_how["how"] == "published"
    assert source.dyntarnl is not None and source.dyntarnl.slots[0].market == pytest.approx(0.30)
    assert source._data()["dyntarnl_kind"]["kind"] == "with_tax_vat"


async def test_a_flexible_load_is_planned_with_the_batteries(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """SPEC-zephyr-control Z2: zephyr.plan_flexible places an EV charge in the cheapest quarters
    before its deadline; the plan carries it as a load the batteries do not feed."""
    from homeassistant.exceptions import ServiceValidationError

    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (17, 30), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    api = await hass.services.async_call(DOMAIN, "get_api", {}, blocking=True, return_response=True)
    assert "plan_flexible" in api["features"]
    deadline = dt_util.now().replace(hour=7, minute=0) + timedelta(days=1)
    result = await hass.services.async_call(
        DOMAIN,
        "plan_flexible",
        {
            "load": "ev",
            "energy_kwh": 11.0,
            "deadline": deadline.isoformat(),
            "max_w": 7400,
            "min_w": 1380,
            "step_w": 230,
            "min_block_min": 30,
        },
        blocking=True,
        return_response=True,
    )
    assert result["reachable"] is True and result["kwh"] == pytest.approx(11.0, abs=0.05) and result["blocks"]
    assert all(datetime.fromisoformat(b["end"]) <= deadline for b in result["blocks"])
    assert all(1380 <= b["power_w"] <= 7400 for b in result["blocks"])
    plan = await hass.services.async_call(DOMAIN, "get_plan", {}, blocking=True, return_response=True)
    assert plan["flexible"]["loads"]["ev"]["reachable"] is True
    excluded = sum(q.get("excluded", 0) for q in plan["timeline"])
    assert excluded >= 11.0 - 0.05  # in the horizon as a load the batteries do not feed
    # Kept over a restart.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert "ev" in entry.runtime_data.flexible.requests
    # Clear, and the checks on the request.
    await hass.services.async_call(DOMAIN, "clear_flexible", {"load": "ev"}, blocking=True)
    assert entry.runtime_data.flexible.requests == {}
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "plan_flexible",
            {"load": "ev", "energy_kwh": 5, "deadline": "2020-01-01T00:00:00+00:00", "max_w": 3000},
            blocking=True,
            return_response=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "plan_flexible",
            {"load": "ev", "energy_kwh": 5, "deadline": deadline.isoformat(), "max_w": 1000, "min_w": 2000},
            blocking=True,
            return_response=True,
        )


async def test_a_flexible_load_has_an_event_and_entities(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """SPEC-zephyr-control Z3: zephyr_plan_changed when its blocks move, and per load the power
    and whether it runs now."""
    events: list[dict[str, Any]] = []
    hass.bus.async_listen("zephyr_plan_changed", lambda e: events.append(dict(e.data)))
    _set_prices(hass)
    await _setup(hass, fake_sets, freezer, (17, 30), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    deadline = dt_util.now().replace(hour=7, minute=0) + timedelta(days=1)
    data = {"load": "ev", "energy_kwh": 7.4, "deadline": deadline.isoformat(), "max_w": 7400, "min_w": 1380}
    result = await hass.services.async_call(DOMAIN, "plan_flexible", data, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert [e["load"] for e in events] == ["ev"] and events[0]["blocks"] == result["blocks"]
    power = hass.states.get("sensor.zephyr_ev_target_power")
    run = hass.states.get("binary_sensor.zephyr_ev_run_now")
    assert power is not None and run is not None and run.state == "off" and float(power.state) == 0
    assert power.attributes["reachable"] is True and power.attributes["blocks"] == result["blocks"]
    # The same plan again: no new event.
    await hass.services.async_call(DOMAIN, "recalculate", {}, blocking=True)
    await hass.async_block_till_done()
    assert len(events) == 1
    # In its first block the entities say so.
    first = datetime.fromisoformat(result["blocks"][0]["start"])
    freezer.move_to(first + timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.zephyr_ev_run_now").state == "on"
    assert float(hass.states.get("sensor.zephyr_ev_target_power").state) == result["blocks"][0]["power_w"]
    await hass.services.async_call(DOMAIN, "clear_flexible", {"load": "ev"}, blocking=True)
    await hass.async_block_till_done()
    assert events[-1]["cleared"] is True and events[-1]["blocks"] == []
    assert hass.states.get("binary_sensor.zephyr_ev_run_now").state == "off"


async def test_a_load_of_zephyr_control_is_registered_and_reports_its_state(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """SPEC-zephyr-control Z5: zephyr.register_load makes a large consumer (once), and the event
    zephyr_control_state is in the plan and on the entities of the flexible load."""
    from homeassistant.exceptions import ServiceValidationError

    hass.states.async_set("sensor.charger_energy", "120.5", {"unit_of_measurement": "kWh", "device_class": "energy"})
    hass.states.async_set("sensor.charger_power", "0", {"unit_of_measurement": "W", "device_class": "power"})
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (17, 30), price_entity=PRICE)
    await _tick(hass, freezer, 10)
    api = await hass.services.async_call(DOMAIN, "get_api", {}, blocking=True, return_response=True)
    assert "register_load" in api["features"]
    data = {"load": "ev", "kind": "ev", "energy_entity": "sensor.charger_energy", "power_entity": "sensor.charger_power"}
    result = await hass.services.async_call(DOMAIN, "register_load", data, blocking=True, return_response=True)
    assert result == {"load": "ev", "known": False, "changed": True, "reload": True}
    await hass.async_block_till_done()
    consumers = entry.runtime_data.control.consumers
    assert [(c.id, c.kind, c.not_from_battery, c.by) for c in consumers] == [("ev", "ev", True, "zephyr_control")]
    # Again at the next start of Control: nothing changes, no reload.
    control = entry.runtime_data.control
    result = await hass.services.async_call(DOMAIN, "register_load", data, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert result["changed"] is False and entry.runtime_data.control is control
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "register_load", {"load": "x", "kind": "ev", "energy_entity": "sensor.missing"}, blocking=True, return_response=True
        )

    # The state Control reports.
    deadline = dt_util.now().replace(hour=7, minute=0) + timedelta(days=1)
    flex = {"load": "ev", "energy_kwh": 7.4, "deadline": deadline.isoformat(), "max_w": 7400}
    await hass.services.async_call(DOMAIN, "plan_flexible", flex, blocking=True, return_response=True)
    await hass.async_block_till_done()
    hass.bus.async_fire("zephyr_control_state", {"load": "ev", "state": "running", "power_w": 7200, "by": "user"})
    await hass.async_block_till_done()
    plan = await hass.services.async_call(DOMAIN, "get_plan", {}, blocking=True, return_response=True)
    assert plan["control"]["ev"]["state"] == "running" and plan["control"]["ev"]["by"] == "user"
    assert hass.states.get("sensor.zephyr_ev_target_power").attributes["control_state"] == "running"
    assert hass.states.get("binary_sensor.zephyr_ev_run_now").attributes["control_by"] == "user"

    result = await hass.services.async_call(DOMAIN, "unregister_load", {"load": "ev"}, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert result["changed"] is True and entry.runtime_data.control.consumers == []
