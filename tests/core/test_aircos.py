"""OPDRACHT-meerdere-aircos: the list of air conditioners, W/A meters and the learned power factor."""

from __future__ import annotations

import pytest

from zephyr_core.aircos import FIRST_ID, aircos_from_options, meter_kind, meter_value
from zephyr_core.excluded_load import METER_HOLD, PF_START, ExcludedLoad, ExcludedLoads

KEYS = {"energy_key": "excluded_energy_entity", "climate_key": "excluded_climate_entity", "list_key": "excluded_aircos"}


def test_old_options_become_airco_1() -> None:
    aircos = aircos_from_options({"excluded_energy_entity": "sensor.a_kwh", "excluded_climate_entity": "climate.a"}, **KEYS)
    assert [(a.id, a.name, a.energy_entity, a.climate_entity) for a in aircos] == [(FIRST_ID, "", "sensor.a_kwh", "climate.a")]
    assert aircos_from_options({}, **KEYS) == []


def test_list_with_airco_1_from_the_loose_options() -> None:
    options = {
        "excluded_energy_entity": "sensor.new_kwh",  # changed in the HA options window
        "excluded_aircos": [
            {"id": "airco", "name": "Woonkamer", "energy_entity": "sensor.old_kwh", "floor": "ground"},
            {
                "id": "airco_2",
                "name": "Slaapkamer",
                "energy_entity": "sensor.b_kwh",
                "power_entity": "sensor.b_a",
                "voltage_entity": "sensor.l1_v",
            },
            {"id": "airco_3", "name": "Zolder", "energy_entity": "", "power_entity": "sensor.c_w"},  # no counter: left out
            {"id": "airco_2", "name": "twice", "energy_entity": "sensor.d_kwh"},  # same id: left out
        ],
    }
    aircos = aircos_from_options(options, **KEYS)
    assert [a.id for a in aircos] == ["airco", "airco_2"]
    assert aircos[0].energy_entity == "sensor.new_kwh" and aircos[0].name == "Woonkamer" and aircos[0].floor == "ground"
    assert aircos[1].voltage_entity == "sensor.l1_v"


def test_airco_1_cleared_in_the_options_window_drops_out() -> None:
    options = {"excluded_aircos": [{"id": "airco", "energy_entity": "sensor.a"}, {"id": "airco_2", "energy_entity": "sensor.b"}]}
    assert [a.id for a in aircos_from_options(options, **KEYS)] == ["airco_2"]


@pytest.mark.parametrize(
    ("unit", "device_class", "kind"),
    [
        ("W", "power", "power"),
        ("kW", None, "power"),
        ("A", "current", "current"),
        ("mA", None, "current"),
        ("kWh", "energy", None),
        (None, "current", "current"),
    ],
)
def test_meter_kind_from_the_unit(unit: str | None, device_class: str | None, kind: str | None) -> None:
    assert meter_kind(unit, device_class) == kind


def test_meter_value_in_w_or_a() -> None:
    assert meter_value("1.58", "kW") == pytest.approx(1580)
    assert meter_value("2700", "mA") == pytest.approx(2.7)
    assert meter_value("unknown", "W") is None


def test_power_meter_wins_over_the_counter_estimate() -> None:
    load = ExcludedLoad()
    load.observe_counter(100.0, 0.0)
    load.observe_counter(100.25, 500.0)  # estimate 1 800 W
    load.set_meter("power")
    load.observe_meter(1234.0, 510.0)
    assert load.power(520.0) == pytest.approx(1234.0) and load.power_source(520.0) == "power"


def test_current_meter_times_voltage_and_power_factor_and_no_age_limit() -> None:
    load = ExcludedLoad()
    load.set_meter("current")
    load.observe_meter(10.0, 0.0)
    assert load.power(1800.0) == pytest.approx(10 * 230 * PF_START)  # 30 min without update: still valid
    load.observe_voltage(240.0, 1800.0)
    assert load.power(1801.0) == pytest.approx(10 * 240 * PF_START)


def test_unknown_is_bridged_for_5_minutes_then_the_counter() -> None:
    load = ExcludedLoad()
    load.observe_counter(100.0, 0.0)
    load.observe_counter(100.25, 500.0)  # estimate 1 800 W
    load.set_meter("power")
    load.observe_meter(900.0, 500.0)
    load.observe_meter(None, 600.0)  # unknown
    assert load.power(600.0 + METER_HOLD - 1) == pytest.approx(900.0)
    later = 600.0 + METER_HOLD + 1
    assert load.power_source(later) == "counter"
    assert load.power(later) == pytest.approx(min(1800.0, 0.25 * 3_600_000 / (later - 500.0)))


def test_power_factor_learned_from_the_counter() -> None:
    # 28-11 at Bjorn: ∫ I dt × 230 V × 0.95 gave 7.15 kWh, the counter 6.25 kWh → cos φ ≈ 0.83.
    load = ExcludedLoad()
    load.set_meter("current")
    load.observe_counter(100.0, 0.0)
    load.observe_meter(10.0, 0.0)
    t, kwh = 0.0, 100.0
    for _ in range(40):
        t += 600.0
        kwh += 10 * 230 * 600 / 3_600_000 * 0.83  # the counter sees cos φ 0.83
        load.observe_counter(kwh, t)
    assert load.power_factor == pytest.approx(0.83, abs=0.01)
    assert load.diagnostics(t)["meter_measures_more"] is False


def test_meter_that_sees_less_than_the_counter_is_reported() -> None:
    load = ExcludedLoad()
    load.set_meter("current")
    load.observe_counter(100.0, 0.0)
    load.observe_meter(2.0, 0.0)
    t, kwh = 0.0, 100.0
    for _ in range(5):
        t += 600.0
        kwh += 0.5  # far more than 2 A × 230 V × 10 min (0.077 kWh)
        load.observe_counter(kwh, t)
    diag = load.diagnostics(t)
    assert diag["power_factor"] == 1.0 and diag["meter_measures_more"] is True


def test_the_sum_goes_to_the_controller_and_one_without_steps_drops_out_alone() -> None:
    a, b = ExcludedLoad(), ExcludedLoad()
    a.observe_counter(10.0, 0.0)
    a.observe_counter(10.25, 500.0)  # 1 800 W
    b.observe_counter(20.0, 0.0)  # no step yet
    loads = ExcludedLoads([("airco", a), ("airco_2", b)])
    assert loads.power(500.0) == pytest.approx(1800.0) and loads.active()
    b.set_meter("power")
    b.observe_meter(600.0, 500.0)
    assert loads.power(500.0) == pytest.approx(2400.0)
    assert loads.first is a and set(loads.energy_by_id()) == {"airco", "airco_2"}
