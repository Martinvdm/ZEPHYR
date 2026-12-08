"""OPDRACHT-zonteller-meerdere: more than one solar production counter, summed."""

from __future__ import annotations

from datetime import datetime

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.zephyr import async_migrate_entry
from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.solar_counters import counters_view, solar_counter_entities, solar_counter_total

from .conftest import FakeSets
from .test_costs import ENERGY, _run, _setup

A, B = "sensor.inverter_total", "sensor.micro_total"


async def test_migration_makes_the_solar_counter_a_list(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=1, minor_version=5, options={"solar_energy_entity": A, "p1_entity": "sensor.p1"})
    entry.add_to_hass(hass)
    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 7
    assert dict(entry.options) == {"solar_energy_entities": [A], "p1_entity": "sensor.p1"}
    empty = MockConfigEntry(domain=DOMAIN, version=1, minor_version=5, options={"solar_energy_entity": None})
    empty.add_to_hass(hass)
    assert await async_migrate_entry(hass, empty)
    assert dict(empty.options) == {}
    assert solar_counter_entities({"solar_energy_entities": A}) == [A]  # an old string still reads as one counter


async def test_the_total_sums_wh_and_kwh_and_is_unknown_when_one_is(hass: HomeAssistant) -> None:
    hass.states.async_set(A, "1200.5", ENERGY)
    hass.states.async_set(B, "350000", {**ENERGY, "unit_of_measurement": "Wh"})
    assert solar_counter_total(hass, [A, B]) == pytest.approx(1550.5)
    hass.states.async_set(B, "unavailable", ENERGY)
    assert solar_counter_total(hass, [A, B]) is None  # no partial sum
    assert solar_counter_total(hass, []) is None
    assert counters_view(hass, [A, B]) == {"count": 2, "valid": [True, False], "own_skipped": 0, "daily": [False, False]}


async def test_one_counter_unavailable_gives_no_observation_and_no_hour(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set(A, "100.0", ENERGY)
    hass.states.async_set(B, "50.0", ENERGY)
    entry = await _setup(hass, fake_sets, freezer, solar_energy_entities=[A, B])
    control, solar = entry.runtime_data.control, entry.runtime_data.solar
    observed: list[float] = []

    class Spy:
        def observe(self, kwh: float, _at: float) -> None:
            observed.append(kwh)

    control.solar_counter = Spy()
    hass.states.async_set(A, "100.2", ENERGY)
    await hass.async_block_till_done()
    assert observed == [pytest.approx(150.2)]
    hass.states.async_set(B, "unavailable", ENERGY)
    hass.states.async_set(A, "100.3", ENERGY)
    await hass.async_block_till_done()
    assert observed == [pytest.approx(150.2)]
    solar.record_counter(datetime(2026, 11, 25, 13, 0))
    assert "2026-11-25" not in solar.history.days
    hass.states.async_set(B, "50.1", ENERGY)
    await hass.async_block_till_done()
    solar.record_counter(datetime(2026, 11, 25, 14, 0))
    assert solar.history.days["2026-11-25"]["counter"] == {"14": pytest.approx(150.4)}


async def test_the_quarter_counts_both_counters_and_a_reset_of_one(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set(A, "100.0", ENERGY)
    hass.states.async_set(B, "50.0", ENERGY)
    entry = await _setup(hass, fake_sets, freezer, solar_energy_entities=[A, B])
    costs = entry.runtime_data.costs
    await _run(hass, freezer, 10)
    hass.states.async_set(A, "100.2", ENERGY)
    hass.states.async_set(B, "50.1", ENERGY)
    await _run(hass, freezer, 900)
    assert costs.current[-1]["solar_ext_kwh"] == pytest.approx(0.3)
    hass.states.async_set(A, "100.4", ENERGY)
    hass.states.async_set(B, "0.05", ENERGY)  # the micro-inverters start from 0 again
    await _run(hass, freezer, 900)
    value = costs.current[-1]["solar_ext_kwh"]
    assert value is not None and 0.0 <= value < 1.0


async def test_a_counter_of_today_is_recognised(hass: HomeAssistant) -> None:
    """OPDRACHT-zonteller-dagreset §2: id, name, last_reset or state_class total; a lifetime counter not."""
    from custom_components.zephyr.solar_counters import counters_view, looks_daily

    energy = {"device_class": "energy", "unit_of_measurement": "kWh", "state_class": "total_increasing"}
    hass.states.async_set("sensor.sma_vandaag", "0.7", energy)
    hass.states.async_set("sensor.pv_yield", "3.1", {**energy, "friendly_name": "PV yield today"})
    hass.states.async_set("sensor.meter_total", "3.1", {**energy, "state_class": "total", "last_reset": "2026-12-07T00:00:00+00:00"})
    hass.states.async_set("sensor.sma_total_yield", "5559.2", {**energy, "friendly_name": "SMA Total yield"})
    assert [looks_daily(hass, e) for e in ("sensor.sma_vandaag", "sensor.pv_yield", "sensor.meter_total", "sensor.sma_total_yield")] == [
        True,
        True,
        True,
        False,
    ]
    assert counters_view(hass, ["sensor.sma_vandaag", "sensor.sma_total_yield"])["daily"] == [True, False]
