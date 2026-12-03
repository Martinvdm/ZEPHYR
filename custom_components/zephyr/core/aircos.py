"""The air conditioners the battery may not feed (B41, OPDRACHT-meerdere-aircos).

The options hold a list (``excluded_aircos``); per air conditioner an energy counter (needed),
optionally a power or current meter (W or A, recognised from the unit), a voltage meter (only
with a current meter; else 230 V), a climate entity and a floor. Installations from before the
list have one air conditioner in three loose options; that one is *airco 1*. Those options stay
the source for airco 1 (the HA options window edits them), so the list and the loose options
never disagree.

Pure Python, no Home Assistant.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

FIRST_ID: Final = "airco"
"""Id of airco 1: the id the single air conditioner always had (floors, hidden, cost log)."""
POWER: Final = "power"
CURRENT: Final = "current"
POWER_UNITS: Final = {"W": 1.0, "kW": 1000.0}
CURRENT_UNITS: Final = {"A": 1.0, "mA": 0.001}


@dataclass(frozen=True, slots=True)
class AircoConfig:
    id: str
    name: str
    """Empty for airco 1 from the loose options: the panel says *Airco*."""
    energy_entity: str
    power_entity: str | None = None
    voltage_entity: str | None = None
    climate_entity: str | None = None
    floor: str | None = None
    temperature: bool = False
    """OPDRACHT-verbruikers-temperatuur: forecast its use from the outdoor temperature (default off)."""
    heating_limit_c: float = 16.0
    outdoor_entity: str | None = None
    """An outdoor temperature sensor; None: the weather forecast entity (also for learning)."""

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "energy_entity": self.energy_entity,
            "power_entity": self.power_entity,
            "voltage_entity": self.voltage_entity,
            "climate_entity": self.climate_entity,
            "floor": self.floor,
            "temperature": self.temperature,
            "heating_limit_c": self.heating_limit_c,
            "outdoor_entity": self.outdoor_entity,
        }


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _limit(value: Any) -> float:
    try:
        limit = float(value)
    except (TypeError, ValueError):
        return 16.0
    return min(max(limit, 10.0), 22.0)


def aircos_from_options(options: Mapping[str, Any], *, energy_key: str, climate_key: str, list_key: str) -> list[AircoConfig]:
    """The air conditioners in order; airco 1 takes its counter and climate entity from the
    loose options (``energy_key``/``climate_key``) when those are set."""
    energy, climate = _text(options.get(energy_key)), _text(options.get(climate_key))
    raw = options.get(list_key)
    items = [dict(i) for i in raw if isinstance(i, Mapping)] if isinstance(raw, list) else []
    out: list[AircoConfig] = []
    seen: set[str] = set()
    for index, item in enumerate(items):
        ident = _text(item.get("id")) or (FIRST_ID if index == 0 else f"airco_{index + 1}")
        if ident in seen:
            continue
        if index == 0:
            item["energy_entity"], item["climate_entity"] = energy, climate if energy else None
        counter = _text(item.get("energy_entity"))
        if counter is None:
            continue
        seen.add(ident)
        current = _text(item.get("power_entity"))
        out.append(
            AircoConfig(
                id=ident,
                name=str(item.get("name") or ""),
                energy_entity=counter,
                power_entity=current,
                voltage_entity=_text(item.get("voltage_entity")) if current else None,
                climate_entity=_text(item.get("climate_entity")),
                floor=_text(item.get("floor")),
                temperature=bool(item.get("temperature")),
                heating_limit_c=_limit(item.get("heating_limit_c")),
                outdoor_entity=_text(item.get("outdoor_entity")),
            )
        )
    if not items and energy:
        out.append(AircoConfig(id=FIRST_ID, name="", energy_entity=energy, climate_entity=climate))
    return out


def meter_kind(unit: Any, device_class: Any = None) -> str | None:
    """``power`` (W, kW), ``current`` (A, mA) or None for another unit (OPDRACHT §1b)."""
    if unit in POWER_UNITS:
        return POWER
    if unit in CURRENT_UNITS:
        return CURRENT
    if unit is None and device_class in (POWER, CURRENT):
        return str(device_class)
    return None


def meter_value(state: Any, unit: Any) -> float | None:
    """The reading in W (power) or A (current); None when not a number."""
    try:
        value = float(state)
    except (TypeError, ValueError):
        return None
    factor = POWER_UNITS.get(unit) or CURRENT_UNITS.get(unit) or 1.0
    return value * factor


# --- shared meters (multi-split; OPDRACHT-airco-gedeelde-meter) --------------------------------

POWER_DIFFERS: Final = "power_differs"
"""Same counter, another power meter: ZEPHYR uses the first one."""
POWER_SHARED: Final = "power_shared"
"""Same power meter, another counter: no group, the meter counts twice."""


@dataclass(frozen=True, slots=True)
class MeterGroup:
    """Air conditioners with the same counter: one outdoor unit, measured once."""

    key: str
    """The id of the first air conditioner of the group."""
    energy_entity: str
    power_entity: str | None
    voltage_entity: str | None
    members: tuple[AircoConfig, ...]

    @property
    def climates(self) -> list[tuple[str, str]]:
        """(air conditioner id, climate entity) of the members that have one."""
        return [(a.id, a.climate_entity) for a in self.members if a.climate_entity]

    @property
    def all_have_climate(self) -> bool:
        return all(a.climate_entity for a in self.members)


def meter_groups(aircos: list[AircoConfig]) -> list[MeterGroup]:
    """One group per counter, in the order of the air conditioners; power and voltage meter of the first."""
    by_counter: dict[str, list[AircoConfig]] = {}
    for airco in aircos:
        by_counter.setdefault(airco.energy_entity, []).append(airco)
    groups: list[MeterGroup] = []
    for counter, members in by_counter.items():
        power = next((a.power_entity for a in members if a.power_entity), None)
        voltage = next((a.voltage_entity for a in members if a.voltage_entity), None)
        groups.append(MeterGroup(members[0].id, counter, power, voltage, tuple(members)))
    return groups


def shared_with(aircos: list[AircoConfig]) -> dict[str, list[str]]:
    """Per air conditioner the others with the same counter (empty: its own meter)."""
    out: dict[str, list[str]] = {}
    for group in meter_groups(aircos):
        ids = [a.id for a in group.members]
        for airco_id in ids:
            out[airco_id] = [other for other in ids if other != airco_id]
    return out


def meter_warnings(aircos: list[AircoConfig]) -> dict[str, str]:
    """Per air conditioner a warning when meters are shared in a way that does not add up (§3)."""
    out: dict[str, str] = {}
    for group in meter_groups(aircos):
        powers = {a.power_entity for a in group.members if a.power_entity}
        if len(powers) > 1:
            for a in group.members:
                if a.power_entity and a.power_entity != group.power_entity:
                    out[a.id] = POWER_DIFFERS
    by_power: dict[str, set[str]] = {}
    for a in aircos:
        if a.power_entity:
            by_power.setdefault(a.power_entity, set()).add(a.energy_entity)
    for a in aircos:
        if a.power_entity and len(by_power[a.power_entity]) > 1:
            out.setdefault(a.id, POWER_SHARED)
    return out
