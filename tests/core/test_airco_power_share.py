"""Indoor units that report the current of one outdoor unit (OPDRACHT-airco-buitenunit-stroom §4)."""

from __future__ import annotations

import pytest

from zephyr_core.aircos import (
    EQUAL_READINGS,
    SAME_DEVICE,
    SAME_ENTITY,
    AircoConfig,
    PowerShare,
    configured_power_pairs,
    meter_groups,
)
from zephyr_core.excluded_load import ExcludedLoad, ExcludedLoads


def _observe(share: PowerShare, readings: dict[str, float], minutes: int, start: float = 0.0) -> float:
    t = start
    for _ in range(minutes * 2):  # every 30 s
        share.observe(t, readings)
        t += 30.0
    return t


def test_equal_current_for_half_an_hour_is_one_outdoor_unit() -> None:
    share = PowerShare()
    _observe(share, {"living": 1.373, "bedroom": 1.373}, 9)
    assert share.groups() == []  # not yet 20 samples
    _observe(share, {"living": 1.373, "bedroom": 1.373}, 2, 9 * 60)
    assert share.groups() == [(["bedroom", "living"], EQUAL_READINGS)]


def test_different_current_is_no_group_and_a_short_lag_is_no_difference() -> None:
    share = PowerShare()
    _observe(share, {"a": 1.373, "b": 2.10}, 30)
    assert share.groups() == []
    lagging = PowerShare()
    t = _observe(lagging, {"a": 1.373, "b": 1.373}, 15)
    lagging.observe(t, {"a": 1.50, "b": 1.373})  # the second meter updates a few seconds later
    lagging.observe(t + 5, {"a": 1.50, "b": 1.50})
    assert lagging.groups() == [(["a", "b"], EQUAL_READINGS)]
    lagging.observe(t + 10, {"a": 2.0, "b": 1.50})
    lagging.observe(t + 80, {"a": 2.0, "b": 1.50})  # a lasting difference splits at once
    assert lagging.groups() == []


def test_two_meters_both_at_zero_say_nothing() -> None:
    share = PowerShare()
    _observe(share, {"a": 0.0, "b": 0.0}, 30)
    assert share.groups() == []


def test_same_entity_or_device_from_the_configuration() -> None:
    aircos = [
        AircoConfig("airco", "Living", "sensor.living_kwh", power_entity="sensor.outdoor_a"),
        AircoConfig("airco_2", "Bedroom", "sensor.bedroom_kwh", power_entity="sensor.outdoor_a"),
        AircoConfig("airco_3", "Office", "sensor.office_kwh", power_entity="sensor.office_a"),
        AircoConfig("airco_4", "Attic", "sensor.attic_kwh", power_entity="sensor.attic_a"),
    ]
    pairs = configured_power_pairs(meter_groups(aircos), {"sensor.office_a": "dev1", "sensor.attic_a": "dev1"})
    assert pairs == {("airco", "airco_2"): SAME_ENTITY, ("airco_3", "airco_4"): SAME_DEVICE}


def _units() -> tuple[ExcludedLoads, ExcludedLoad, ExcludedLoad]:
    living, bedroom = ExcludedLoad(("heat",), has_climate=True), ExcludedLoad(("heat",), has_climate=True)
    for load in (living, bedroom):
        load.set_meter("power")
        load.observe_meter(300.0, 0.0)  # both report the outdoor unit
        load.observe_counter(0.0, 0.0)
    loads = ExcludedLoads([("airco", living), ("airco_2", bedroom)])
    loads.set_power_groups([["airco", "airco_2"]])
    return loads, living, bedroom


def test_one_unit_on_counts_the_outdoor_unit_once() -> None:
    loads, living, bedroom = _units()
    living.observe_climate("heat", "heating", 1.0, "airco")
    bedroom.observe_climate("off", "off", 1.0, "airco_2")
    assert living.used_power(2.0) == 300 and bedroom.used_power(2.0) == 0
    assert loads.used_power(2.0) == pytest.approx(300)
    assert loads.power(2.0) == pytest.approx(300)


def test_both_on_counts_the_outdoor_unit_once() -> None:
    loads, living, bedroom = _units()
    living.observe_climate("heat", "heating", 1.0, "airco")
    bedroom.observe_climate("heat", "heating", 1.0, "airco_2")
    assert living.used_power(2.0) == 300 and bedroom.used_power(2.0) == 300  # each reports the whole unit
    assert loads.used_power(2.0) == pytest.approx(300)
    assert loads.power(2.0) == pytest.approx(300)
    loads.set_power_groups([])
    assert loads.used_power(2.0) == pytest.approx(600)  # without the group: twice


def test_the_kwh_stay_per_unit() -> None:
    loads, living, _bedroom = _units()
    living.observe_climate("heat", "heating", 1.0, "airco")
    living.observe_counter(1.0, 600.0)
    assert loads.measured_by_id() == {"airco": pytest.approx(1.0), "airco_2": 0.0}


def test_readings_of_ordinary_consumers_count_as_well() -> None:
    """The detector does not care whether a unit may run from the battery: keys are meter groups."""
    share = PowerShare()
    _observe(share, {"airco": 1.4, "airco_2": 1.4, "heat_pump": 3.0}, 15)
    assert share.groups() == [(["airco", "airco_2"], EQUAL_READINGS)]
