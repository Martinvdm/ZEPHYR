"""Grid targets as number entities, so an automation can change them per season.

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
from .const import CONF_TARGET_GRID_CHARGE, CONF_TARGET_GRID_DELIVER
from .entity import ZephyrControlEntity

TARGETS: dict[str, tuple[float, float]] = {
    CONF_TARGET_GRID_DELIVER: (-200.0, 200.0),
    CONF_TARGET_GRID_CHARGE: (-500.0, 100.0),
}


async def async_setup_entry(hass: HomeAssistant, entry: ZephyrConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([ZephyrGridTarget(entry.runtime_data, entry, key) for key in TARGETS])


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
