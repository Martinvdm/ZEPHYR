"""SPEC-zephyr-control Z5: loads of ZEPHYR Control in the list of large consumers."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.zephyr.core.aircos import aircos_from_options
from custom_components.zephyr.core.control_loads import (
    BY_CONTROL,
    ControlStates,
    LoadError,
    LoadRegistration,
    register,
    registered,
    unregister,
)

EV = LoadRegistration(load="ev", kind="ev", energy_entity="sensor.charger_energy", power_entity="sensor.charger_power")


def _consumers(items: list, energy: str | None, climate: str | None) -> list:
    options = {"excluded_aircos": items, "excluded_energy_entity": energy, "excluded_climate_entity": climate}
    return aircos_from_options(
        options, energy_key="excluded_energy_entity", climate_key="excluded_climate_entity", list_key="excluded_aircos"
    )


def test_a_new_load_is_added_after_the_users_air_conditioner() -> None:
    """An installation from before the list (airco 1 only in the loose options): airco 1 stays first."""
    result = register(None, "sensor.airco_energy", "climate.living", EV)
    assert result.changed and not result.known and result.load == "ev"
    assert [i["id"] for i in result.items] == ["airco", "ev"]
    assert (result.first_energy, result.first_climate) == ("sensor.airco_energy", "climate.living")
    consumers = _consumers(result.items, result.first_energy, result.first_climate)
    ev = consumers[1]
    assert (ev.id, ev.kind, ev.not_from_battery, ev.by, ev.power_entity) == ("ev", "ev", True, BY_CONTROL, "sensor.charger_power")
    assert consumers[0].by is None and consumers[0].climate_entity == "climate.living"
    assert registered(result.items) == ["ev"]


def test_a_load_as_the_only_consumer_is_the_first_one() -> None:
    result = register([], None, None, EV)
    assert result.first_energy == "sensor.charger_energy" and result.first_climate is None
    consumers = _consumers(result.items, result.first_energy, result.first_climate)
    assert [c.id for c in consumers] == ["ev"] and consumers[0].by == BY_CONTROL


def test_registering_the_same_again_changes_nothing() -> None:
    first = register(None, "sensor.airco_energy", None, EV)
    again = register(first.items, first.first_energy, first.first_climate, EV)
    assert not again.changed and again.items == first.items


def test_the_users_own_consumer_is_used_not_added() -> None:
    """The user already has the charge point in ZEPHYR: Control gets its id, nothing changes."""
    items = [
        {"id": "airco", "name": "", "energy_entity": "sensor.airco_energy"},
        {"id": "airco_2", "name": "Laadpaal", "energy_entity": "sensor.charger_energy", "kind": "ev"},
    ]
    result = register(items, "sensor.airco_energy", None, EV)
    assert result.known and not result.changed and result.load == "airco_2"
    # Also airco 1 from the loose options only.
    result = register(None, "sensor.charger_energy", None, EV)
    assert result.known and result.load == "airco" and not result.changed


def test_an_id_of_the_user_or_another_loads_counter_is_refused() -> None:
    items = [{"id": "airco", "energy_entity": "sensor.airco_energy"}, {"id": "ev", "energy_entity": "sensor.other"}]
    with pytest.raises(LoadError, match="load_taken"):
        register(items, "sensor.airco_energy", None, EV)
    with pytest.raises(LoadError, match="load_taken"):
        register(None, None, None, LoadRegistration(load="airco", kind="ev", energy_entity="sensor.x"))
    with pytest.raises(LoadError, match="bad_kind"):
        register(None, None, None, LoadRegistration(load="x", kind="car", energy_entity="sensor.x"))
    first = register(None, None, None, EV)
    boiler = LoadRegistration(load="boiler", kind="other", energy_entity="sensor.charger_energy")
    with pytest.raises(LoadError, match="meter_taken"):
        register(first.items, first.first_energy, first.first_climate, boiler)


def test_a_new_registration_keeps_what_the_user_set_in_the_panel() -> None:
    first = register(None, "sensor.airco_energy", None, EV)
    items = [dict(i) for i in first.items]
    items[1]["floor"] = "garage"
    changed = LoadRegistration(load="ev", kind="ev", energy_entity="sensor.charger_energy", not_from_battery=False, name="Auto")
    result = register(items, first.first_energy, first.first_climate, changed)
    assert result.changed and result.items[1]["floor"] == "garage" and result.items[1]["name"] == "Auto"
    assert result.items[1]["not_from_battery"] is False and result.items[1]["power_entity"] is None


def test_kind_decides_the_default_of_not_from_the_battery() -> None:
    heat_pump = LoadRegistration(load="wp", kind="heat_pump", energy_entity="sensor.wp_energy")
    result = register(None, None, None, heat_pump)
    assert result.items[0]["not_from_battery"] is False


def test_unregister_removes_only_what_control_added() -> None:
    first = register(None, "sensor.airco_energy", None, EV)
    result = unregister(first.items, first.first_energy, first.first_climate, "ev")
    assert result.changed and [i["id"] for i in result.items] == ["airco"] and result.first_energy == "sensor.airco_energy"
    result = unregister(first.items, first.first_energy, first.first_climate, "airco")
    assert not result.changed
    # The first one leaves: the loose options go with it.
    only = register([], None, None, EV)
    result = unregister(only.items, only.first_energy, only.first_climate, "ev")
    assert result.items == [] and result.first_energy is None


def test_control_states_keep_the_last_one_per_load() -> None:
    states = ControlStates()
    now = datetime(2026, 12, 8, 12, tzinfo=UTC)
    assert states.report({"load": "ev", "state": "running", "power_w": 7200, "by": "user"}, now) == "ev"
    assert states.report({"load": "ev", "state": "charging"}, now) is None  # unknown state
    assert states.report({"state": "off"}, now) is None
    assert states.report({"load": "wm", "state": "blocked", "power_w": True, "by": "someone"}, now) == "wm"
    view = states.view()
    assert view["ev"] == {"state": "running", "power_w": 7200.0, "by": "user", "at": now.isoformat()}
    assert view["wm"]["by"] == "control" and view["wm"]["power_w"] is None
