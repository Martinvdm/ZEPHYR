"""OPDRACHT-meerdere-aircos: the list of air conditioners, W/A meters and the learned power factor."""

from __future__ import annotations

import pytest

from zephyr_core.aircos import (
    FIRST_ID,
    POWER_DIFFERS,
    POWER_SHARED,
    AircoConfig,
    aircos_from_options,
    meter_groups,
    meter_kind,
    meter_value,
    meter_warnings,
    not_from_battery,
    shared_with,
)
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
    # 28-11 at ∫ I dt × 230 V × 0.95 gave 7.15 kWh, the counter 6.25 kWh → cos φ ≈ 0.83.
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


# --- shared meters (multi-split; OPDRACHT-airco-gedeelde-meter) ---------------------------------


def _four() -> list[AircoConfig]:
    """Like the tester: four indoor units, two counters (two multi-splits)."""
    return [
        AircoConfig("airco", "Woonkamer", "sensor.a_kwh", "sensor.a_w", climate_entity="climate.woon"),
        AircoConfig("airco_2", "Slaapkamer", "sensor.a_kwh", "sensor.a_w", climate_entity="climate.slaap"),
        AircoConfig("airco_3", "Werkkamer", "sensor.b_kwh", "sensor.b_w", climate_entity="climate.werk"),
        AircoConfig("airco_4", "Kamer 4", "sensor.b_kwh", "sensor.b_w", climate_entity="climate.kamer_4"),
    ]


def _loads(aircos: list[AircoConfig]) -> ExcludedLoads:
    groups = meter_groups(aircos)
    by_group = {g.key: ExcludedLoad(("heat",), has_climate=g.all_have_climate) for g in groups}
    return ExcludedLoads((a.id, by_group[g.key]) for g in groups for a in g.members)


def test_four_aircos_two_counters_count_each_meter_once() -> None:
    aircos = _four()
    groups = meter_groups(aircos)
    assert [(g.key, [a.id for a in g.members]) for g in groups] == [("airco", ["airco", "airco_2"]), ("airco_3", ["airco_3", "airco_4"])]
    loads = _loads(aircos)
    a, b = loads.loads["airco"], loads.loads["airco_3"]
    assert loads.loads["airco_2"] is a and loads.loads["airco_4"] is b
    for load, watts, source in ((a, 1000.0, "airco"), (b, 600.0, "airco_3")):
        load.set_meter("power")
        load.observe_meter(watts, 0.0)
        load.observe_climate("heat", "heating", 0.0, source)
    assert loads.power(1.0) == pytest.approx(1600.0)  # not 3200
    for load, kwh in ((a, 10.0), (b, 20.0)):
        load.observe_counter(kwh, 0.0)
        load.observe_counter(kwh + 0.5, 600.0)
    assert loads.energy_total == pytest.approx(1.0)  # each counter once
    assert loads.energy_by_id() == {"airco": 0.5, "airco_2": 0.5, "airco_3": 0.5, "airco_4": 0.5}
    assert shared_with(aircos) == {"airco": ["airco_2"], "airco_2": ["airco"], "airco_3": ["airco_4"], "airco_4": ["airco_3"]}
    assert meter_warnings(aircos) == {}


def test_shared_meter_stays_blocked_while_any_indoor_unit_heats() -> None:
    load = _loads(_four()).loads["airco"]
    load.set_meter("power")
    load.observe_meter(1200.0, 0.0)
    load.observe_climate("heat", "heating", 0.0, "airco")
    load.observe_climate("off", "off", 0.0, "airco_2")
    assert load.active() and load.power(1.0) == pytest.approx(1200.0)
    # The living room goes off while the bedroom heats: still blocked, no new start.
    load.observe_climate("heat", "heating", 5.0, "airco_2")
    load.observe_climate("off", "off", 6.0, "airco")
    assert load.active() and load.power(7.0) == pytest.approx(1200.0)
    load.observe_climate("off", "off", 8.0, "airco_2")
    assert not load.active() and load.power(9.0) == 0.0


@pytest.mark.parametrize(
    ("first", "second", "blocked"), [(("heat", "heating"), ("cool", "cooling"), True), (("cool", "cooling"), ("cool", "cooling"), False)]
)
def test_heat_and_cool_on_one_meter(first: tuple[str, str], second: tuple[str, str], blocked: bool) -> None:
    load = _loads(_four()).loads["airco"]
    load.observe_climate(*first, 0.0, "airco")
    load.observe_climate(*second, 0.0, "airco_2")
    assert load.active() is blocked


def test_meters_that_do_not_add_up_are_reported() -> None:
    same_counter = [
        AircoConfig("airco", "A", "sensor.a_kwh", "sensor.a_w"),
        AircoConfig("airco_2", "B", "sensor.a_kwh", "sensor.other_w"),
    ]
    group = meter_groups(same_counter)[0]
    assert group.power_entity == "sensor.a_w"  # the first one is used
    assert meter_warnings(same_counter) == {"airco_2": POWER_DIFFERS}
    same_power = [
        AircoConfig("airco", "A", "sensor.a_kwh", "sensor.a_w"),
        AircoConfig("airco_2", "B", "sensor.b_kwh", "sensor.a_w"),
    ]
    assert len(meter_groups(same_power)) == 2
    assert meter_warnings(same_power) == {"airco": POWER_SHARED, "airco_2": POWER_SHARED}


def test_own_meter_works_as_before() -> None:
    one = [AircoConfig("airco", "A", "sensor.a_kwh", climate_entity="climate.a")]
    loads = _loads(one)
    load = loads.loads["airco"]
    load.observe_climate("heat", "heating", 0.0)  # the old call without a source still works
    assert load.active() and shared_with(one) == {"airco": []}


def test_kinds_and_not_from_battery_with_their_defaults() -> None:
    """OPDRACHT-verbruikers-temperatuur §1: old entries stay air conditioners not fed from the battery;
    a heat pump may run from the battery by default, has no climate entity and can have more counters."""
    from zephyr_core.aircos import HEAT_PUMP, OTHER, not_from_battery

    options = {
        "excluded_energy_entity": "sensor.a_kwh",
        "excluded_climate_entity": "climate.a",
        "excluded_aircos": [
            {"id": "airco", "energy_entity": "sensor.a_kwh"},
            {
                "id": "airco_2",
                "kind": "heat_pump",
                "energy_entity": "sensor.wp_out_kwh",
                "energy_entities": ["sensor.wp_out_kwh", "sensor.wp_in_kwh", "sensor.wp_in_kwh"],
                "climate_entity": "climate.wp",
            },
            {"id": "airco_3", "kind": "other", "energy_entity": "sensor.boiler_kwh", "not_from_battery": True},
            {"id": "airco_4", "kind": "bogus", "energy_entity": "sensor.x_kwh"},
        ],
    }
    a, wp, boiler, bogus = aircos_from_options(options, **KEYS)
    assert (a.kind, a.not_from_battery, a.climate_entity) == ("airco", True, "climate.a")
    assert (wp.kind, wp.not_from_battery, wp.climate_entity) == (HEAT_PUMP, False, None)
    assert wp.energy_entities == ["sensor.wp_out_kwh", "sensor.wp_in_kwh"]
    assert (boiler.kind, boiler.not_from_battery) == (OTHER, True)
    assert bogus.kind == "airco" and bogus.not_from_battery
    assert [c.id for c in not_from_battery([a, wp, boiler, bogus])] == ["airco", "airco_3", "airco_4"]
    assert wp.as_dict()["energy_entities"] == ["sensor.wp_out_kwh", "sensor.wp_in_kwh"]


# --- modes per air conditioner (OPDRACHT-airco-standen) -----------------------------------------


def _list(items: list[dict[str, object]], shared: list[str] | None = None) -> list[AircoConfig]:
    options: dict[str, object] = {"excluded_energy_entity": items[0]["energy_entity"], "excluded_aircos": items}
    if items[0].get("climate_entity"):
        options["excluded_climate_entity"] = items[0]["climate_entity"]
    if shared is not None:
        options["excluded_hvac_modes"] = shared
    return aircos_from_options(options, **KEYS)


def test_migration_gives_each_airco_the_shared_list_or_none() -> None:
    items: list[dict[str, object]] = [
        {"id": "airco", "energy_entity": "sensor.a_kwh", "climate_entity": "climate.a", "not_from_battery": True},
        {"id": "airco_2", "energy_entity": "sensor.b_kwh", "climate_entity": "climate.b", "not_from_battery": False},
        {"id": "airco_3", "energy_entity": "sensor.c_kwh", "not_from_battery": True},
    ]
    a, b, c = _list(items, shared=["heat", "cool"])
    assert a.excluded_modes == ("heat", "cool") and a.not_from_battery
    assert b.excluded_modes == () and not b.not_from_battery
    assert c.not_from_battery  # no climate entity: the switch stays, always out of the battery
    assert _list(items)[0].excluded_modes == ("heat",)  # nothing stored: the old default


def test_own_modes_are_the_choice_with_a_climate() -> None:
    items: list[dict[str, object]] = [
        {"id": "airco", "energy_entity": "sensor.a_kwh", "climate_entity": "climate.a", "excluded_modes": []},
        {"id": "airco_2", "energy_entity": "sensor.b_kwh", "climate_entity": "climate.b", "excluded_modes": ["cool"]},
    ]
    a, b = _list(items, shared=["heat"])
    assert a.excluded_modes == () and not a.not_from_battery  # empty: always from the battery, still counted
    assert b.excluded_modes == ("cool",) and b.not_from_battery
    assert not_from_battery([a, b]) == [b]
    assert a.as_dict()["excluded_modes"] == [] and b.as_dict()["excluded_modes"] == ["cool"]


def test_a_shared_meter_uses_each_members_own_modes() -> None:
    load = ExcludedLoad(("heat",), has_climate=True, modes_by_source={"airco": ("heat",), "airco_2": ("cool",)})
    load.observe_counter(1.0, 0.0)
    load.observe_climate("cool", "cooling", 1.0, "airco")
    assert not load.active()  # cooling is fine for the living room
    load.observe_climate("cool", "cooling", 2.0, "airco_2")
    assert load.active()  # the bedroom may not cool from the battery
    load.observe_climate("off", None, 3.0, "airco_2")
    assert not load.active()
    assert load.blocked_modes == frozenset({"heat", "cool"})


def test_a_charge_point_is_out_of_the_battery_by_default_and_never_on_the_weather() -> None:
    """OPDRACHT-ui-verbruiker-naam-per-soort §1: the kind ``ev``; read like ``other``."""
    from zephyr_core.aircos import EV, not_from_battery

    options = {
        "excluded_energy_entity": "sensor.a_kwh",
        "excluded_aircos": [
            {"id": "airco", "kind": "heat_pump", "energy_entity": "sensor.a_kwh"},
            {"id": "airco_2", "kind": "ev", "energy_entity": "sensor.ev_kwh", "climate_entity": "climate.x", "temperature": True},
            {"id": "airco_3", "kind": "ev", "energy_entity": "sensor.ev2_kwh", "not_from_battery": False},
        ],
    }
    wp, ev, ev_fed = aircos_from_options(options, **KEYS)
    assert (ev.kind, ev.not_from_battery, ev.climate_entity, ev.temperature, ev.excluded_modes) == (EV, True, None, False, ())
    assert (ev_fed.kind, ev_fed.not_from_battery) == (EV, False)
    assert [c.id for c in not_from_battery([wp, ev, ev_fed])] == ["airco_2"]
    again = aircos_from_options({**options, "excluded_aircos": [wp.as_dict(), ev.as_dict()]}, **KEYS)
    assert [(c.kind, c.not_from_battery) for c in again] == [("heat_pump", False), (EV, True)]


def test_a_quooker_may_use_the_battery_and_never_follows_the_weather() -> None:
    """A boiling-water tap: read like ``other``, from the battery by default, no temperature forecast."""
    from zephyr_core.aircos import QUOOKER

    options = {
        "excluded_energy_entity": "sensor.a_kwh",
        "excluded_aircos": [
            {"id": "airco", "kind": "heat_pump", "energy_entity": "sensor.a_kwh"},
            {"id": "airco_2", "kind": "quooker", "energy_entity": "sensor.q_kwh", "climate_entity": "climate.x", "temperature": True},
        ],
    }
    _wp, q = aircos_from_options(options, **KEYS)
    assert (q.kind, q.not_from_battery, q.climate_entity, q.temperature, q.excluded_modes) == (QUOOKER, False, None, False, ())
