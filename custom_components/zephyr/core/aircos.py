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

DEFAULT_MODES: Final = ("heat",)
"""A new air conditioner, and the shared list before it was per air conditioner."""
FIRST_ID: Final = "airco"
"""Id of airco 1: the id the single air conditioner always had (floors, hidden, cost log)."""
AIRCO: Final = "airco"
HEAT_PUMP: Final = "heat_pump"
EV: Final = "ev"
"""A charge point (OPDRACHT-ui-verbruiker-naam-per-soort): not from the battery by default, no
forecast on the outdoor temperature."""
QUOOKER: Final = "quooker"
"""A boiling-water tap: short bursts to keep the water hot. May use the battery by default, no
forecast on the outdoor temperature."""
OTHER: Final = "other"
KINDS: Final = (AIRCO, HEAT_PUMP, EV, QUOOKER, OTHER)
"""OPDRACHT-verbruikers-temperatuur §1: the large consumers in the list (before 0.8.246 only air conditioners)."""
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
    cooling_limit_c: float = 22.0
    """OPDRACHT-airco-koelgrens: above this it cools (only with a climate entity that can cool)."""
    outdoor_entity: str | None = None
    """An outdoor temperature sensor; None: the weather forecast entity (also for learning)."""
    kind: str = AIRCO
    """``airco``, ``heat_pump``, ``ev`` or ``other``; only an air conditioner has a climate entity and modes."""
    not_from_battery: bool = True
    """B41: the battery does not feed it (an air conditioner only in the blocked modes; without a
    climate entity always). Off: ordinary house use that may come from the battery, only forecast
    on its own (default for a heat pump and other consumers)."""
    excluded_modes: tuple[str, ...] = ("heat",)
    """OPDRACHT-airco-standen: the climate modes in which this air conditioner may not run from the
    battery. Empty: always from the battery (still counted and forecast). With a climate entity
    this is the choice itself: ``not_from_battery`` = any mode chosen."""
    extra_energy: tuple[str, ...] = ()
    """More counters of the same consumer (a heat pump's indoor unit, backup heater), added up for
    learning its use. The exclusion (B41) uses the first counter only."""
    by: str | None = None
    """``zephyr_control``: registered by ZEPHYR Control (SPEC-zephyr-control Z5); None: by the user."""

    @property
    def energy_entities(self) -> list[str]:
        return [self.energy_entity, *self.extra_energy]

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
            "cooling_limit_c": self.cooling_limit_c,
            "outdoor_entity": self.outdoor_entity,
            "kind": self.kind,
            "not_from_battery": self.not_from_battery,
            "excluded_modes": list(self.excluded_modes),
            "energy_entities": self.energy_entities,
            "by": self.by,
        }


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _limit(value: Any) -> float:
    try:
        limit = float(value)
    except (TypeError, ValueError):
        return 16.0
    return min(max(limit, 10.0), 22.0)


def _cool_limit(value: Any) -> float:
    try:
        limit = float(value)
    except (TypeError, ValueError):
        return 22.0
    return min(max(limit, 18.0), 28.0)


def aircos_from_options(
    options: Mapping[str, Any],
    *,
    energy_key: str,
    climate_key: str,
    list_key: str,
    modes_key: str = "excluded_hvac_modes",
) -> list[AircoConfig]:
    """The air conditioners in order; airco 1 takes its counter and climate entity from the
    loose options (``energy_key``/``climate_key``) when those are set.

    OPDRACHT-airco-standen: the modes per air conditioner. Stored before as one list for all
    (``modes_key``, default heat): an air conditioner without its own list gets that list when it
    was not fed from the battery, else none. Nothing changes for the user."""
    shared = options.get(modes_key)
    shared_modes = tuple(m for m in shared if isinstance(m, str)) if isinstance(shared, list) else DEFAULT_MODES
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
        kind = str(item["kind"]) if item.get("kind") in KINDS else AIRCO  # before 0.8.246: all air conditioners
        nfb = item.get("not_from_battery")
        nfb_old = bool(nfb) if isinstance(nfb, bool) else kind in (AIRCO, EV)
        own = item.get("excluded_modes")
        modes: tuple[str, ...] = shared_modes if nfb_old else ()
        if isinstance(own, list):
            modes = tuple(dict.fromkeys(m for m in own if isinstance(m, str)))
        climate_entity = _text(item.get("climate_entity")) if kind == AIRCO else None
        # With a climate entity the modes are the choice; without one the switch stays (always out).
        not_fed = bool(modes) if kind == AIRCO and climate_entity else nfb_old
        extra_raw = item.get("energy_entities")
        extra = tuple(
            dict.fromkeys(e for e in (extra_raw if isinstance(extra_raw, list) else []) if isinstance(e, str) and e and e != counter)
        )
        out.append(
            AircoConfig(
                id=ident,
                name=str(item.get("name") or ""),
                energy_entity=counter,
                power_entity=current,
                voltage_entity=_text(item.get("voltage_entity")) if current else None,
                climate_entity=climate_entity,
                floor=_text(item.get("floor")),
                kind=kind,
                not_from_battery=not_fed,
                excluded_modes=modes if kind == AIRCO else (),
                extra_energy=extra,
                # A car or a tap of boiling water does not follow the weather.
                temperature=bool(item.get("temperature")) and kind not in (EV, QUOOKER),
                heating_limit_c=_limit(item.get("heating_limit_c")),
                cooling_limit_c=_cool_limit(item.get("cooling_limit_c")),
                outdoor_entity=_text(item.get("outdoor_entity")),
                by=_text(item.get("by")),
            )
        )
    if not items and energy:
        out.append(
            AircoConfig(
                id=FIRST_ID,
                name="",
                energy_entity=energy,
                climate_entity=climate,
                excluded_modes=shared_modes,
                not_from_battery=bool(shared_modes) or climate is None,
            )
        )
    return out


def not_from_battery(consumers: list[AircoConfig]) -> list[AircoConfig]:
    """The consumers the battery may not feed (B41): only these are excluded by the controller,
    counted apart in the cost log and kept out of the house profile."""
    return [c for c in consumers if c.not_from_battery]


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


# --- one outdoor unit, several meters (OPDRACHT-airco-buitenunit-stroom) -------------------------

EQUAL_WINDOW: Final = 1800.0
"""s: readings over the last 30 minutes."""
EQUAL_MIN: Final = 20
"""Equal readings in the window before two meters are one outdoor unit."""
EQUAL_NONZERO: Final = 5
"""Of which this many above ``EQUAL_FLOOR``: two meters that are both 0 say nothing."""
EQUAL_FLOOR: Final = 0.05
"""A or kW·1000… : in the meter's own unit (A or W) a reading this small counts as 0."""
EQUAL_TOLERANCE: Final = 0.005
"""Relative: equal within 0.5 %."""
SAMPLE_EVERY: Final = 30.0
"""s between two samples of a pair."""
DIFF_HOLD: Final = 60.0
"""s a difference must last to count: two meters of one unit update a few seconds apart."""
EQUAL_READINGS: Final = "equal_readings"
SAME_DEVICE: Final = "same_device"
SAME_ENTITY: Final = "same_entity"


class PowerShare:
    """Meters (per meter group) that report the same outdoor unit: always the same reading.

    ``observe`` takes the readings of all meters now (W or A, None when away); a pair is one unit
    after ``EQUAL_MIN`` equal samples in 30 minutes, ``EQUAL_NONZERO`` of them not 0, and no
    difference that lasted ``DIFF_HOLD``. A lasting difference splits it at once."""

    def __init__(self) -> None:
        self._samples: dict[tuple[str, str], list[tuple[float, bool]]] = {}
        self._last: dict[tuple[str, str], float] = {}
        self._diff_since: dict[tuple[str, str], float] = {}
        self.fixed: dict[tuple[str, str], str] = {}
        """Pairs known from the configuration (``same_entity``, ``same_device``)."""

    def observe(self, now: float, readings: Mapping[str, float | None]) -> None:
        keys = sorted(k for k, v in readings.items() if v is not None)
        for i, a in enumerate(keys):
            for b in keys[i + 1 :]:
                pair = (a, b)
                va, vb = float(readings[a] or 0.0), float(readings[b] or 0.0)
                equal = abs(va - vb) <= EQUAL_TOLERANCE * max(abs(va), abs(vb), EQUAL_FLOOR)
                if not equal:
                    since = self._diff_since.setdefault(pair, now)
                    if now - since >= DIFF_HOLD:
                        self._samples[pair] = []  # a real difference: not one unit
                    continue
                self._diff_since.pop(pair, None)
                if now - self._last.get(pair, -SAMPLE_EVERY) < SAMPLE_EVERY:
                    continue
                self._last[pair] = now
                nonzero = max(va, vb) > EQUAL_FLOOR
                samples = [s for s in self._samples.get(pair, []) if now - s[0] <= EQUAL_WINDOW]
                samples.append((now, nonzero))
                self._samples[pair] = samples

    def _shared(self, pair: tuple[str, str]) -> bool:
        samples = self._samples.get(pair, [])
        return len(samples) >= EQUAL_MIN and sum(1 for _, nz in samples if nz) >= EQUAL_NONZERO

    def pairs(self) -> dict[tuple[str, str], str]:
        """The pairs that are one unit, with how that was found."""
        out = dict(self.fixed)
        for pair in self._samples:
            if pair not in out and self._shared(pair):
                out[pair] = EQUAL_READINGS
        return out

    def groups(self) -> list[tuple[list[str], str]]:
        """Connected keys (two or more), sorted, with how (the configuration before readings)."""
        parent: dict[str, str] = {}

        def find(x: str) -> str:
            while parent.setdefault(x, x) != x:
                x = parent[x]
            return x

        found = self.pairs()
        for a, b in found:
            parent[find(a)] = find(b)
        members: dict[str, list[str]] = {}
        for key in parent:
            members.setdefault(find(key), []).append(key)
        out = []
        for keys in members.values():
            if len(keys) > 1:
                hows = {how for (a, b), how in found.items() if a in keys}
                how = next((h for h in (SAME_ENTITY, SAME_DEVICE) if h in hows), EQUAL_READINGS)
                out.append((sorted(keys), how))
        return sorted(out)


def configured_power_pairs(groups: list[MeterGroup], device_of: Mapping[str, str | None]) -> dict[tuple[str, str], str]:
    """Meter groups whose power meter is the same entity, or on the same device (outdoor unit)."""
    out: dict[tuple[str, str], str] = {}
    with_meter = [g for g in groups if g.power_entity]
    for i, a in enumerate(with_meter):
        for b in with_meter[i + 1 :]:
            pair = tuple(sorted((a.key, b.key)))
            if a.power_entity == b.power_entity:
                out[pair] = SAME_ENTITY  # type: ignore[index]
            elif (device := device_of.get(a.power_entity or "")) is not None and device == device_of.get(b.power_entity or ""):
                out[pair] = SAME_DEVICE  # type: ignore[index]
    return out
