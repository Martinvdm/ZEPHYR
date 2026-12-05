"""Grid targets and the total maximum power as number entities, so an automation can change them.

OPDRACHT-doel-net-instelbaar §2. A change is written to the options: the panel, *Configureren*
and the entity show one and the same value, and the controller takes it over at its next step
(no reload: the fields are live, ``reload=False``).
"""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ZephyrConfigEntry, ZephyrRuntime
from .const import (
    CONF_MAX_CHARGE_POWER,
    CONF_MAX_DELIVER_POWER,
    CONF_MIN_POWER_CHARGE,
    CONF_MIN_POWER_DELIVER,
    CONF_TARGET_GRID_CHARGE,
    CONF_TARGET_GRID_DELIVER,
)
from .entity import ZephyrControlEntity

TARGETS: dict[str, tuple[float, float]] = {
    CONF_TARGET_GRID_DELIVER: (-200.0, 200.0),
    CONF_TARGET_GRID_CHARGE: (-500.0, 100.0),
}


async def async_setup_entry(hass: HomeAssistant, entry: ZephyrConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    entities: list[NumberEntity] = [ZephyrGridTarget(entry.runtime_data, entry, key) for key in TARGETS]
    entities += [ZephyrMaxPower(entry.runtime_data, entry, key) for key in (CONF_MAX_CHARGE_POWER, CONF_MAX_DELIVER_POWER)]
    entities += [ZephyrMinPower(entry.runtime_data, entry, key) for key in (CONF_MIN_POWER_DELIVER, CONF_MIN_POWER_CHARGE)]
    from .peak_entities import ZephyrPeakTarget, peak_possible

    if peak_possible(entry.runtime_data):  # OPDRACHT-capaciteitstarief: only in Flanders
        entities.append(ZephyrPeakTarget(entry.runtime_data, entry))
    async_add_entities(entities)


class ZephyrGridTarget(ZephyrControlEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1.0
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_icon = "mdi:transmission-tower"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, key: str) -> None:
        super().__init__(runtime, entry, key, "number")
        self._entry = entry
        self._key = key
        self._attr_native_min_value, self._attr_native_max_value = TARGETS[key]

    @property
    def native_value(self) -> float:
        return float(getattr(self._control.engine.settings, self._key))

    async def async_set_native_value(self, value: float) -> None:
        options = {**self._entry.options, self._key: float(value)}
        self.hass.config_entries.async_update_entry(self._entry, options=options)


class ZephyrMaxPower(ZephyrControlEntity, NumberEntity):
    """Max charge or deliver power of all sets together (OPDRACHT-max-vermogen-en-netgrens A).

    0 = automatic: the sum of what the sets report. Written to the options like the panel does.
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_step = 10.0
    _attr_native_min_value = 0.0
    _attr_native_max_value = 10000.0
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_icon = "mdi:battery-arrow-up-outline"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, key: str) -> None:
        super().__init__(runtime, entry, key, "number")
        self._entry = entry
        self._key = key
        if key == CONF_MAX_DELIVER_POWER:
            self._attr_icon = "mdi:battery-arrow-down-outline"

    @property
    def native_value(self) -> float:
        value = getattr(self._control.engine.settings, self._key)
        return float(value) if value is not None else 0.0

    async def async_set_native_value(self, value: float) -> None:
        options = dict(self._entry.options)
        if value > 0:
            options[self._key] = int(value)
        else:
            options.pop(self._key, None)
        self.hass.config_entries.async_update_entry(self._entry, options=options)


class ZephyrMinPower(ZephyrControlEntity, NumberEntity):
    """Smallest power per direction (MEET-W9 §7.1.5). 0 = automatic: the model's standard.

    Shows the value in use; a value below the model's floor is raised to the floor.
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_step = 5.0
    _attr_native_min_value = 0.0
    _attr_native_max_value = 300.0
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_icon = "mdi:arrow-collapse-down"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, key: str) -> None:
        super().__init__(runtime, entry, key, "number")
        self._entry = entry
        self._key = key

    @property
    def native_value(self) -> float:
        s = self._control.engine.settings
        return float(s.min_for(1) if self._key == CONF_MIN_POWER_CHARGE else s.min_power)

    async def async_set_native_value(self, value: float) -> None:
        options = dict(self._entry.options)
        if value > 0:
            floor = self._control.min_power_model()[3]
            low = floor[1] if self._key == CONF_MIN_POWER_CHARGE else floor[0]
            options[self._key] = max(int(value), low)
        else:
            options.pop(self._key, None)
        self.hass.config_entries.async_update_entry(self._entry, options=options)
