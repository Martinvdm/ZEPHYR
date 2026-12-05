"""Quarter peak shaving as entities (OPDRACHT-capaciteitstarief §5): the switch, the target and two
sensors. Only when the tariffs are Belgian in Flanders when ZEPHYR starts; unavailable when that
changes later. The switch and the target are written to the options, like the panel does."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory, UnitOfPower

from . import ZephyrConfigEntry, ZephyrRuntime
from .const import CONF_PEAK_SHAVING, CONF_PEAK_TARGET
from .core.peak import MIN_PEAK_KW
from .entity import ZephyrControlEntity


def peak_possible(runtime: ZephyrRuntime) -> bool:
    return runtime.control is not None and runtime.control.peak_possible


class _PeakEntity(ZephyrControlEntity):
    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, key: str, platform: str) -> None:
        super().__init__(runtime, entry, key, platform)
        self._entry = entry

    @property
    def available(self) -> bool:
        return self._control.peak_possible

    def _write(self, key: str, value: Any) -> None:
        options = dict(self._entry.options)
        if value is None:
            options.pop(key, None)
        else:
            options[key] = value
        self.hass.config_entries.async_update_entry(self._entry, options=options)


class ZephyrPeakSwitch(_PeakEntity, SwitchEntity):
    """``switch.zephyr_peak_shaving``."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:chart-bell-curve-cumulative"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry) -> None:
        super().__init__(runtime, entry, "peak_shaving", "switch")

    @property
    def is_on(self) -> bool:
        return self._control.engine.peak.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._write(CONF_PEAK_SHAVING, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._write(CONF_PEAK_SHAVING, False)


class ZephyrPeakTarget(_PeakEntity, NumberEntity):
    """``number.zephyr_peak_target``: 0 = automatic (the month peak so far, at least 2.5 kW)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0.0
    _attr_native_max_value = 25.0
    _attr_native_step = 0.1
    _attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
    _attr_icon = "mdi:arrow-collapse-down"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry) -> None:
        super().__init__(runtime, entry, "peak_target", "number")

    @property
    def native_value(self) -> float:
        return float(self._control.engine.peak.fixed_target_kw or 0.0)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"target_kw": round(self._control.engine.peak.target_kw(), 2)}

    async def async_set_native_value(self, value: float) -> None:
        self._write(CONF_PEAK_TARGET, None if value <= 0 else round(max(float(value), MIN_PEAK_KW), 1))


class _PeakSensor(_PeakEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
    _attr_suggested_display_precision = 2


class ZephyrQuarterPeakSensor(_PeakSensor):
    """``sensor.zephyr_quarter_peak_forecast``: the expected average of the running quarter."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:timer-sand"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry) -> None:
        super().__init__(runtime, entry, "quarter_peak_forecast", "sensor")

    def _view(self) -> dict[str, Any]:
        return self._control.engine.peak_view(time.time())

    @property
    def native_value(self) -> float | None:
        forecast = self._view()["quarter"]["forecast_kw"]
        return None if forecast is None else round(forecast, 1)  # 0.1 kW: not a new state every second

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        view = self._view()
        quarter = view["quarter"]
        return {
            "target_kw": view["target_kw"],
            "now_kw": round(quarter["now_kw"], 1),
            "acting": quarter["acted"],
            "missed": quarter["missed"],
        }


class ZephyrMonthPeakSensor(_PeakSensor):
    """``sensor.zephyr_month_peak``: the highest quarter of this month (the meter's when higher)."""

    _attr_icon = "mdi:chart-timeline-variant-shimmer"

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry) -> None:
        super().__init__(runtime, entry, "month_peak", "sensor")

    @property
    def native_value(self) -> float:
        return float(round(self._control.engine.peak_view(time.time())["month"]["peak_kw"], 2))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        month = self._control.engine.peak_view(time.time())["month"]
        return {
            "average_12_months_kw": month["avg12_kw"],
            "at": month["at"],
            "shaved_quarters": month["shaved"],
            "exceeded_quarters": month["exceeded"],
        }
