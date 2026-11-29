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

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "energy_entity": self.energy_entity,
            "power_entity": self.power_entity,
            "voltage_entity": self.voltage_entity,
            "climate_entity": self.climate_entity,
            "floor": self.floor,
        }


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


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
