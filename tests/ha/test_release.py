"""Release checks (SPEC-planner §10.2): an upgrade from stored data of an older version, and a whole
night live with the cost log across midnight. Both must run without an error in the log."""

from __future__ import annotations

import itertools
import json
from datetime import datetime
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.zephyr.cost_recorder import FILL_VERSION
from custom_components.zephyr.diagnostics import async_get_config_entry_diagnostics

from .conftest import FakeSets
from .test_costs import EZ_URL
from .test_planner import PRICE, _set_prices, _setup, _tick

OLD_FIELDS = ("status", "coverage", "daylight", "measured_share", "pools", "stored_kwh", "fill", "fill_kwh", "fill_causes", "source")
"""Fields a quarter from before 0.8.31 does not have."""


@pytest.fixture(autouse=True)
async def _amsterdam(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(datetime(2026, 11, 26, 0, 0, 0, tzinfo=dt_util.get_default_time_zone()))


def _errors(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelname in ("ERROR", "CRITICAL") and "zephyr" in r.name]


def _plain(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


async def _reload(hass: HomeAssistant, entry: Any) -> None:
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def test_upgrade_from_an_old_version_keeps_the_data(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    """A log and options as an old version stored them start without errors; the repairs run once,
    no quarter, kWh or profile is lost, and a second start changes nothing more."""
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 59), price_entity=PRICE)
    await _tick(hass, freezer, 60 + 2 * 3600, step=30)  # two whole hours in the log and the profile
    costs = entry.runtime_data.costs
    planner = entry.runtime_data.planner
    before = [dict(r) for r in costs.current]
    assert len(before) >= 8
    profile = _plain(planner.profile.as_dict())
    day = dt_util.now().date().isoformat()
    import_day = costs.days[day]["import_kwh"]

    # As an old version left it: no repairs done, quarters without the later fields, options of
    # config-entry minor version 1.
    for record in costs.current:
        for key in OLD_FIELDS:
            record.pop(key, None)
    costs.fill_version = 0
    await costs.async_save()
    hass.config_entries.async_update_entry(entry, minor_version=1, options={**entry.options, "live_off_after_restart": True})
    await hass.async_block_till_done()
    await _reload(hass, entry)

    costs = entry.runtime_data.costs
    after = costs.current
    assert costs.fill_version == FILL_VERSION and entry.minor_version >= 2
    assert entry.options["live_off_after_restart"] is False
    assert [r["start"] for r in after] == [r["start"] for r in before]
    assert all(r.get("status") in ("measured", "estimated") for r in after)
    assert sum(r["import_kwh"] for r in after) == pytest.approx(sum(r["import_kwh"] for r in before), abs=1e-6)
    assert costs.days[day]["import_kwh"] == pytest.approx(import_day, abs=1e-3)
    learned = entry.runtime_data.planner.profile
    assert learned.mean_count >= profile["mean_count"]  # nothing lost (it may have learned on)

    # A second start: nothing to repair any more, the log stays as it is.
    first = _plain(costs.current)
    await _reload(hass, entry)
    assert _plain(entry.runtime_data.costs.current) == first
    assert _errors(caplog) == []


async def test_a_night_live_with_the_cost_log_across_midnight(
    hass: HomeAssistant,
    fake_sets: FakeSets,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """22:00–01:00 live in Dynamic Forecasting: every quarter in the log, both days complete, the
    plan and the diagnostics there, no error in the log."""
    aioclient_mock.get(EZ_URL, json={"Prices": []})  # the price check after midnight (no internet in tests)
    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (21, 59), price_entity=PRICE)
    await hass.services.async_call(
        "select", "select_option", {"entity_id": "select.zephyr_mode", "option": "dynamic_forecasting"}, blocking=True
    )
    await _tick(hass, freezer, 30)  # the P1 reports, the set is online
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.zephyr_control"}, blocking=True)
    await _tick(hass, freezer, 30 + 2 * 3600 - 60, step=30)  # to 23:59
    _set_prices(hass, tomorrow=False)  # the source does not move on at midnight
    await _tick(hass, freezer, 60 + 3600, step=30)  # to 01:00

    control = entry.runtime_data.control
    assert not control.shadow
    costs = entry.runtime_data.costs
    starts = sorted(costs.records_since(dt_util.as_utc(datetime(2026, 11, 26, 22, 0, tzinfo=dt_util.get_default_time_zone()))))
    assert len(starts) == 12  # 22:00 … 00:45
    gaps = [b for a, b in itertools.pairwise(starts) if (b - a).total_seconds() != 900]
    assert gaps == []
    assert "2026-11-26" in costs.days and "2026-11-27" in costs.days
    assert hass.states.get("sensor.zephyr_plan_state").state in ("active", "price_reserve")
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["planner"]["snapshots"] and diag["control"]["live"]
    assert _errors(caplog) == []


async def test_a_reload_keeps_what_the_planner_learned_just_before(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """*Bewaren en herstarten* reloads ZEPHYR: a save still on its delay was lost (found by the upgrade test)."""
    from custom_components.zephyr.core.load_profile import WORKDAY

    _set_prices(hass)
    entry = await _setup(hass, fake_sets, freezer, (9, 59), price_entity=PRICE)
    planner = entry.runtime_data.planner
    planner.profile.learn(WORKDAY, 10, 0.9)
    planner._save(60)  # as after a learned hour: written a minute later
    await _reload(hass, entry)
    assert entry.runtime_data.planner.profile.values[WORKDAY][10] == pytest.approx(0.9)
