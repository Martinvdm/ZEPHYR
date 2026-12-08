"""Binary sensors per set: online and fault."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ZephyrConfigEntry, ZephyrRuntime
from .const import DOMAIN
from .coordinator import SetCoordinator
from .entity import ZephyrApplianceEntity, ZephyrControlEntity, ZephyrFlexibleEntity, ZephyrSetEntity


async def async_setup_entry(hass: HomeAssistant, entry: ZephyrConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    appliances = entry.runtime_data.appliances
    if appliances is not None:
        for appliance in appliances.appliances.values():
            entities: list[BinarySensorEntity] = [ZephyrApplianceStartSensor(appliances, appliance, entry, "start_now", "binary_sensor")]
            if appliance.power_entity:
                entities.append(ZephyrApplianceRunningSensor(appliances, appliance, entry, "running", "binary_sensor"))
            async_add_entities(entities, config_subentry_id=appliance.id)
    # 0.8.152: "Duur uur" is gone with the price window of zero-meter control; remove the old entity.
    registry = er.async_get(hass)
    old = registry.async_get_entity_id("binary_sensor", DOMAIN, f"{entry.entry_id}_expensive_hour")
    if old is not None:
        registry.async_remove(old)
    async_add_entities([ZephyrP1Sensor(entry.runtime_data, entry), ZephyrNegativePriceSensor(entry.runtime_data, entry)])
    for subentry_id, coordinator in entry.runtime_data.coordinators.items():
        async_add_entities(
            [ZephyrOnlineSensor(coordinator, entry), ZephyrFaultSensor(coordinator, entry)],
            config_subentry_id=subentry_id,
        )
    flexible = entry.runtime_data.flexible
    if flexible is not None:
        # SPEC-zephyr-control Z3: per flexible load whether its plan has it run now.
        def add(load: str) -> None:
            async_add_entities([ZephyrFlexibleRunSensor(entry.runtime_data, entry, load)])

        for load in list(flexible.requests):
            add(load)
        entry.async_on_unload(flexible.async_on_new_load(add))


class ZephyrOnlineSensor(ZephyrSetEntity, BinarySensorEntity):
    """On when the set answers; always available itself."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry) -> None:
        super().__init__(coordinator, entry, "online", "binary_sensor")

    @property
    def available(self) -> bool:
        return self.coordinator.data is not None

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data and self.coordinator.data.online)

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        h = self.coordinator.health
        return {"offline_episodes": h.episodes_offline, "last_error": h.last_error}


class ZephyrFaultSensor(ZephyrSetEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry) -> None:
        super().__init__(coordinator, entry, "fault", "binary_sensor")

    @property
    def is_on(self) -> bool:
        data = self.coordinator.data
        return bool(data and data.report and data.report.fault)


class ZephyrP1Sensor(ZephyrControlEntity, BinarySensorEntity):
    """On when the P1 meter reports fresh values."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry) -> None:
        super().__init__(runtime, entry, "p1_ok", "binary_sensor")

    @property
    def is_on(self) -> bool:
        result = self._control.result
        return bool(result and result.p1_ok)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        result = self._control.result
        return {"source": self._control.p1_entity, "interval_s": result.p1_interval if result else None}


class ZephyrNegativePriceSensor(ZephyrControlEntity, BinarySensorEntity):
    """On while the export price of this quarter is below zero (SPEC-zephyr-control §4.3)."""

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry) -> None:
        super().__init__(runtime, entry, "negative_price", "binary_sensor")

    @property
    def is_on(self) -> bool:
        curtail = self._runtime.curtail
        return bool(curtail is not None and curtail.negative)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        curtail = self._runtime.curtail
        return {"sell_price": None if curtail is None or curtail.sell is None else round(curtail.sell, 4)}


class ZephyrApplianceRunningSensor(ZephyrApplianceEntity, BinarySensorEntity):
    """The appliance runs now (from its smart plug)."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    @property
    def is_on(self) -> bool | None:
        return self.appliance.running


class ZephyrApplianceStartSensor(ZephyrApplianceEntity, BinarySensorEntity):
    """On at the start of a planned run, for 30 minutes or until the run is seen (B36 automatic start).

    For an automation that starts the appliance (Home Connect, Miele, a smart plug); ZEPHYR itself
    switches nothing.
    """

    _attr_icon = "mdi:play-circle-outline"

    @property
    def is_on(self) -> bool:
        return self.manager.starting(self.appliance.id) is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        run = self.manager.starting(self.appliance.id)
        if run is None or run.start is None:
            return None
        minutes = int(run.details.get("minutes") or 0)
        return {
            "start": run.start.isoformat(),
            "finish": (run.start + timedelta(minutes=minutes)).isoformat() if minutes else None,
            "done_before": run.window_end.isoformat(),
        }


class ZephyrFlexibleRunSensor(ZephyrFlexibleEntity, BinarySensorEntity):
    """On while the plan has the flexible load run in this quarter."""

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, load: str) -> None:
        super().__init__(runtime, entry, load, "run_now", "binary_sensor")

    @property
    def is_on(self) -> bool:
        return self._flexible.power_now(self._load) > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return self._control_attributes()
