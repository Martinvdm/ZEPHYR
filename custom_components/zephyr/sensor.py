"""Sensors: per set and totals (read-only in M2)."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    MATCH_ALL,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import ZephyrConfigEntry, ZephyrRuntime
from .const import CONF_SET_CYCLES_BEFORE
from .control import ZephyrControl
from .coordinator import SetCoordinator, SetData
from .core.cycles import Cycles, set_cycles, total_cycles
from .core.engine import Action, ReasonCode
from .core.forecast_plan import ACTION_KEYS, PlanOutcome, PlanState, reason
from .core.models import PackReport, SetStatus
from .core.record_throttle import PowerThrottle, RssiThrottle, SlowThrottle
from .core.totals import Totals
from .cost_recorder import CostRecorder
from .energy_recorder import EnergyRecorder
from .entity import (
    InstallationIds,
    ZephyrApplianceEntity,
    ZephyrControlEntity,
    ZephyrFlexibleEntity,
    ZephyrSetEntity,
    ZephyrTotalEntity,
    installation_device,
)
from .planner_runner import PlanRunner

StateValue = float | int | str | None


@dataclass(frozen=True, kw_only=True)
class ZephyrSetSensorDescription(SensorEntityDescription):
    value_fn: Callable[[SetData], StateValue]


@dataclass(frozen=True, kw_only=True)
class ZephyrTotalSensorDescription(SensorEntityDescription):
    value_fn: Callable[[Totals], StateValue]


def _r(fn: Callable[[SetData], StateValue]) -> Callable[[SetData], StateValue]:
    """Guard against a missing report."""

    def wrapped(data: SetData) -> StateValue:
        return fn(data) if data.report is not None else None

    return wrapped


SET_SENSORS: tuple[ZephyrSetSensorDescription, ...] = (
    ZephyrSetSensorDescription(
        key="state_of_charge",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_r(lambda d: d.report.soc if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_r(lambda d: d.report.battery_power_ac if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="charge_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,  # recorder: ``power`` (+ charging / − delivering) is enough
        value_fn=_r(lambda d: max(d.report.battery_power_ac, 0.0) if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="discharge_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,  # recorder: ``power`` (+ charging / − delivering) is enough
        value_fn=_r(lambda d: max(-d.report.battery_power_ac, 0.0) if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="solar_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=_r(lambda d: d.report.solar_power if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="status",
        device_class=SensorDeviceClass.ENUM,
        options=[s.value for s in SetStatus],
        value_fn=lambda d: d.status.value,
    ),
    ZephyrSetSensorDescription(
        key="capacity",
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda d: d.capacity.capacity_kwh if d.capacity else None,
    ),
    ZephyrSetSensorDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_r(lambda d: d.report.max_pack_temperature if d.report else None),
    ),
    # OPDRACHT-sensor-omvormertemperatuur: the inverter itself (hyperTmp), as the panel shows it.
    ZephyrSetSensorDescription(
        key="inverter_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_r(lambda d: d.report.enclosure_temperature if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="offgrid_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=_r(lambda d: d.report.offgrid_power if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="device_min_soc",
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_r(lambda d: d.report.min_soc if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="device_max_soc",
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_r(lambda d: d.report.max_soc if d.report else None),
    ),
    ZephyrSetSensorDescription(
        key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_r(lambda d: d.report.rssi if d.report else None),
    ),
)

TOTAL_SENSORS: tuple[ZephyrTotalSensorDescription, ...] = (
    ZephyrTotalSensorDescription(
        key="state_of_charge",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda t: t.soc,
    ),
    ZephyrTotalSensorDescription(
        key="energy_stored",
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda t: t.energy_kwh,
    ),
    ZephyrTotalSensorDescription(
        key="capacity",
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda t: t.capacity_kwh,
    ),
    ZephyrTotalSensorDescription(
        key="power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda t: t.power,
    ),
    ZephyrTotalSensorDescription(
        key="charge_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda t: t.charge_power,
    ),
    ZephyrTotalSensorDescription(
        key="discharge_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda t: t.discharge_power,
    ),
    ZephyrTotalSensorDescription(
        key="solar_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda t: t.solar_power,
    ),
    ZephyrTotalSensorDescription(key="sets_online", state_class=SensorStateClass.MEASUREMENT, value_fn=lambda t: t.sets_online),
)


async def async_setup_entry(hass: HomeAssistant, entry: ZephyrConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    runtime = entry.runtime_data
    async_add_entities(ZephyrTotalSensor(runtime, entry, d) for d in TOTAL_SENSORS)
    assert runtime.control is not None
    async_add_entities(ZephyrControlSensor(runtime, entry, d) for d in CONTROL_SENSORS)
    from .peak_entities import ZephyrMonthPeakSensor, ZephyrQuarterPeakSensor, peak_possible

    if peak_possible(runtime):  # OPDRACHT-capaciteitstarief: only in Flanders
        async_add_entities([ZephyrQuarterPeakSensor(runtime, entry), ZephyrMonthPeakSensor(runtime, entry)])
    if runtime.planner is not None:
        async_add_entities(ZephyrPlanSensor(runtime.planner, entry, d) for d in PLAN_SENSORS)
    if runtime.costs is not None:
        async_add_entities(ZephyrCostSensor(runtime.costs, entry, kind, period) for kind in ("costs", "savings") for period in COST_PERIODS)
    energy = runtime.energy
    if energy is not None:
        with_solar = any(
            c.data is not None and c.data.report is not None and c.data.report.solar_power_inputs for c in runtime.coordinators.values()
        )
        async_add_entities(ZephyrEnergyTotalSensor(energy, entry, key) for key in ENERGY_TOTALS if key != "solar" or with_solar)
        async_add_entities([ZephyrCyclesTotalSensor(runtime, energy, entry)])
    appliances = runtime.appliances
    if appliances is not None:
        for appliance in appliances.appliances.values():
            async_add_entities(
                [
                    ZephyrAppliancePlannedSensor(appliances, appliance, entry, "planned", "sensor"),
                    ZephyrApplianceBestStartSensor(appliances, appliance, entry, "best_start", "sensor"),
                ],
                config_subentry_id=appliance.id,
            )
    single = len(runtime.coordinators) == 1
    for subentry_id, coordinator in runtime.coordinators.items():
        if energy is not None:
            report = coordinator.data.report if coordinator.data is not None else None
            async_add_entities(
                (
                    ZephyrSetEnergySensor(coordinator, entry, energy, counter)
                    for counter in ENERGY_SET_SENSORS
                    if counter != "solar" or (report is not None and report.solar_power_inputs)
                ),
                config_subentry_id=subentry_id,
            )
        if energy is not None:
            async_add_entities([ZephyrSetCyclesSensor(coordinator, entry, runtime, energy)], config_subentry_id=subentry_id)
        _add_pack_sensors(coordinator, entry, async_add_entities, subentry_id)
        async_add_entities(
            [
                *(ZephyrSetSensor(coordinator, entry, d, single) for d in SET_SENSORS),
                ZephyrSetSetpointSensor(coordinator, entry, runtime.control, single),
                ZephyrSetCounterSensor(coordinator, entry, runtime.control, "write_count"),
                ZephyrSetCounterSensor(coordinator, entry, runtime.control, "switch_count"),
            ],
            config_subentry_id=subentry_id,
        )
    _flexible_entities(runtime, entry, async_add_entities)


def _flexible_entities(runtime: ZephyrRuntime, entry: ZephyrConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    """SPEC-zephyr-control Z3: per flexible load the power its plan has now (also for new loads)."""
    flexible = runtime.flexible
    if flexible is None:
        return

    def add(load: str) -> None:
        async_add_entities([ZephyrFlexiblePowerSensor(runtime, entry, load)])

    for load in list(flexible.requests):
        add(load)
    entry.async_on_unload(flexible.async_on_new_load(add))


class ZephyrFlexiblePowerSensor(ZephyrFlexibleEntity, SensorEntity):
    """W the plan has for the flexible load in this quarter (0: not now)."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, load: str) -> None:
        super().__init__(runtime, entry, load, "target_power", "sensor")

    @property
    def native_value(self) -> float:
        return round(self._flexible.power_now(self._load))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        plan = self._flexible.plans.get(self._load)
        request = self._flexible.requests.get(self._load)
        return {
            "blocks": plan.blocks() if plan is not None else [],
            "kwh": round(plan.kwh, 3) if plan is not None else 0.0,
            "need_kwh": request.energy_kwh if request is not None else 0.0,
            "reachable": plan.reachable if plan is not None else False,
            "deadline": request.deadline.isoformat() if request is not None else None,
        } | self._control_attributes()


POWER_KEYS = frozenset(
    {"power", "charge_power", "discharge_power", "solar_power", "offgrid_power", "setpoint", "grid_power", "grid_headroom", "solar_surplus"}
)
"""Recorder §2.3: these write a new state only by the rules of ``PowerThrottle``."""
PER_SET_SINGLE_OFF = frozenset({"power", "charge_power", "discharge_power", "setpoint"})
"""Recorder §2.5: with one set these duplicate the total: diagnostic and off by default."""


class ZephyrSetSensor(ZephyrSetEntity, SensorEntity):
    entity_description: ZephyrSetSensorDescription

    def __init__(
        self, coordinator: SetCoordinator, entry: ZephyrConfigEntry, description: ZephyrSetSensorDescription, single: bool = False
    ) -> None:
        super().__init__(coordinator, entry, description.key, "sensor")
        self.entity_description = description
        key = description.key
        self._throttle = PowerThrottle() if key in POWER_KEYS else None
        self._rssi = RssiThrottle() if key == "rssi" else None
        self._rssi_value: float | None = None
        self._was_available: bool | None = None
        if single and key in PER_SET_SINGLE_OFF:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False

    @callback
    def _handle_coordinator_update(self) -> None:
        now = time.monotonic()
        data = self.coordinator.data
        value = self.entity_description.value_fn(data) if data is not None else None
        if self.available != self._was_available:
            # Online/offline always shows at once, whatever the throttle says.
            self._was_available = self.available
            if self._throttle is not None:
                self._throttle.written(None if value is None else float(value), now)
            super()._handle_coordinator_update()
            return
        if self._rssi is not None:
            write, self._rssi_value = self._rssi.value(None if value is None else float(value), now)
            if write:
                self.async_write_ha_state()
            return
        if self._throttle is not None and not self._throttle.should_write(None if value is None else float(value), now):
            return
        super()._handle_coordinator_update()

    @property
    def available(self) -> bool:
        if self.entity_description.key == "status":
            return self.coordinator.data is not None  # status shows "offline" itself
        return super().available

    @property
    def native_value(self) -> StateValue:
        if self._rssi is not None:
            return None if self._rssi_value is None else round(self._rssi_value)
        data = self.coordinator.data
        return self.entity_description.value_fn(data) if data is not None else None


class ZephyrTotalSensor(ZephyrTotalEntity, SensorEntity):
    entity_description: ZephyrTotalSensorDescription

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, description: ZephyrTotalSensorDescription) -> None:
        super().__init__(runtime, entry, description.key, "sensor")
        self.entity_description = description
        self._throttle = PowerThrottle() if description.key in POWER_KEYS else None

    @callback
    def _handle_update(self) -> None:
        if self._throttle is not None:
            value = self.entity_description.value_fn(self._runtime.totals())
            if not self._throttle.should_write(None if value is None else float(value), time.monotonic()):
                return
        super()._handle_update()

    @property
    def native_value(self) -> StateValue:
        return self.entity_description.value_fn(self._runtime.totals())


# --- control loop (M3: shadow mode) ---------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ZephyrControlSensorDescription(SensorEntityDescription):
    value_fn: Callable[[ZephyrControl], StateValue]
    attrs_fn: Callable[[ZephyrControl], dict[str, Any] | None] = lambda c: None


def _language(control: ZephyrControl) -> str:
    return str(control.hass.config.language or "en")


CONTROL_SENSORS: tuple[ZephyrControlSensorDescription, ...] = (
    # SPEC-zephyr-control Z4: what other loads may still use now (ZEPHYR Control, docs/API.md).
    ZephyrControlSensorDescription(
        key="grid_headroom",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.grid_room()["headroom_w"],
        attrs_fn=lambda c: {k: v for k, v in c.grid_room().items() if k in ("phases_w", "grid_w", "battery_w", "limits")},
    ),
    ZephyrControlSensorDescription(
        key="solar_surplus",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.grid_room()["surplus_w"],
    ),
    ZephyrControlSensorDescription(
        key="setpoint",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c: c.result.setpoint if c.result else None,
    ),
    ZephyrControlSensorDescription(
        key="grid_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        # A copy of the user's own P1 sensor, which the recorder keeps already (recorder §2.1).
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda c: c.result.grid_power if c.result else None,
    ),
    ZephyrControlSensorDescription(
        key="action",
        device_class=SensorDeviceClass.ENUM,
        options=[a.value for a in Action],
        value_fn=lambda c: c.result.action.value if c.result else None,
    ),
    ZephyrControlSensorDescription(
        key="reason",
        # Recorder §2.2: the state is the code (a new state only when the decision changes); the
        # text with its numbers is an attribute that is not recorded.
        device_class=SensorDeviceClass.ENUM,
        options=[code.value for code in ReasonCode],
        value_fn=lambda c: c.result.reason.code.value if c.result else None,
        attrs_fn=lambda c: {"text": c.result.reason.text(_language(c)), "params": dict(c.result.reason.params)} if c.result else None,
    ),
    ZephyrControlSensorDescription(
        key="control",
        device_class=SensorDeviceClass.ENUM,
        options=["shadow", "active"],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: "shadow" if c.shadow else "active",
    ),
)


class ZephyrControlSensor(ZephyrControlEntity, SensorEntity):
    entity_description: ZephyrControlSensorDescription
    _unrecorded_attributes = frozenset({"text", "params", "phases_w", "grid_w", "battery_w", "limits"})

    def __init__(self, runtime: ZephyrRuntime, entry: ZephyrConfigEntry, description: ZephyrControlSensorDescription) -> None:
        super().__init__(runtime, entry, description.key, "sensor")
        self.entity_description = description
        self._throttle = PowerThrottle() if description.key in POWER_KEYS else None

    @callback
    def _handle_update(self) -> None:
        if self._throttle is not None:
            value = self.entity_description.value_fn(self._control)
            if not self._throttle.should_write(None if value is None else float(value), time.monotonic()):
                return
        super()._handle_update()

    def _fingerprint(self) -> object:
        # The reason: a new state only when the code changes, not with every number in its text.
        if self.entity_description.key == "reason":
            return self.state
        return super()._fingerprint()

    @property
    def native_value(self) -> StateValue:
        return self.entity_description.value_fn(self._control)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.entity_description.attrs_fn(self._control)


class ZephyrSetSetpointSensor(ZephyrSetEntity, SensorEntity):
    """What ZEPHYR would command this set (in shadow mode not sent)."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry, control: ZephyrControl, single: bool = False) -> None:
        super().__init__(coordinator, entry, "setpoint", "sensor")
        self._control = control
        self._throttle = PowerThrottle()
        self._was_available: bool | None = None
        if single:  # recorder §2.5: the same as sensor.zephyr_setpoint
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._control.async_add_listener(self._on_control))

    @callback
    def _handle_coordinator_update(self) -> None:
        """The control loop decides when to write, not the set's report; only online/offline is written at once."""
        if self.available != self._was_available:
            self._was_available = self.available
            self.async_write_ha_state()

    @callback
    def _on_control(self) -> None:
        value = self._value()
        if value != self._attr_native_value and self._throttle.should_write(None if value is None else float(value), time.monotonic()):
            self.async_write_ha_state()

    def _value(self) -> int | None:
        result = self._control.result
        return result.targets.get(self.coordinator.subentry_id) if result else None

    @property
    def native_value(self) -> int | None:
        self._attr_native_value = self._value()
        return self._attr_native_value


class ZephyrSetCounterSensor(ZephyrSetEntity, SensorEntity):
    """Writes (RAM + flash) or relay switches of this set over the last 24 hours (B33).

    In shadow mode the writes are what ZEPHYR would send; relay switches are what
    the set really does.
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset(
        {"ram_1h", "ram_24h", "flash_1h", "flash_24h", "skipped_1h", "skipped_24h", "flash_paused", "relay_1h", "relay_24h", "sent"}
        | {f"flash_{cause}_24h" for cause in ("standby", "soc_limits", "startup", "grid_reverse", "test")}
    )

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry, control: ZephyrControl, key: str) -> None:
        super().__init__(coordinator, entry, key, "sensor")
        self._control = control
        self._key = key
        self._throttle = SlowThrottle()  # recorder §2.6: at most once per 5 min
        self._was_available: bool | None = None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Only the control loop, through the throttle, writes; online/offline at once."""
        if self.available != self._was_available:
            self._was_available = self.available
            self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._control.async_add_listener(self._on_control))

    def _counts(self) -> dict[str, int]:
        return self._control.engine.counters(time.monotonic()).get(self.coordinator.subentry_id, {})

    @callback
    def _on_control(self) -> None:
        value = self._value(self._counts())
        if value != self._attr_native_value and self._throttle.should_write(value, time.monotonic()):
            self.async_write_ha_state()

    def _value(self, counts: dict[str, int]) -> int | None:
        if self._key == "write_count":
            return counts.get("ram_24h", 0) + counts.get("flash_24h", 0)
        return counts.get("relay_24h")  # None (unknown) when the set does not report acStatus

    @property
    def native_value(self) -> int | None:
        self._attr_native_value = self._value(self._counts())
        return self._attr_native_value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        counts = self._counts()
        if self._key == "write_count":
            keys: tuple[str, ...] = ("ram_1h", "ram_24h", "flash_1h", "flash_24h", "skipped_1h", "skipped_24h", "flash_paused")
            causes = {k: v for k, v in counts.items() if k.startswith("flash_") and k.endswith("_24h") and k != "flash_24h"}
            return {k: counts.get(k, 0) for k in keys} | causes | {"sent": not self._control.shadow}
        else:
            keys = ("relay_1h", "relay_24h")
            if "relay_24h" not in counts:
                return {"relay_reported": False, "sent": not self._control.shadow}
        return {k: counts.get(k, 0) for k in keys} | {"sent": not self._control.shadow}


COST_PERIODS = ("today", "month", "year")


class ZephyrCostSensor(InstallationIds, SensorEntity):
    """Costs or savings of today, this month or this year (B38). € incl. VAT, without fixed costs."""

    _unrecorded_attributes = frozenset({MATCH_ALL})  # recorder §2.8: the summary changes every quarter

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "EUR"
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 2

    def __init__(self, costs: CostRecorder, entry: ZephyrConfigEntry, kind: str, period: str) -> None:
        self._costs = costs
        self._kind = kind
        self._period = period
        key = f"{kind}_{period}"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self.entity_id = f"sensor.zephyr_{key}"
        self._attr_device_info = installation_device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._costs.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> float | None:
        summary = self._costs.summary(self._period)
        value = summary.cost if self._kind == "costs" else summary.savings
        return None if value is None else round(value, 2)

    @property
    def last_reset(self) -> datetime:
        first, _ = self._costs.period(self._period)
        return dt_util.start_of_local_day(first)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self._costs.summary(self._period).as_dict()
        extra: dict[str, Any] = {"tariffs": self._costs.tariffs.tariffs_for(dt_util.now().date()).source}
        if self._kind == "savings":
            # OPDRACHT-besparing-zon: the saving split; solar and total only with a solar counter.
            extra.update({"solar": data["savings_solar"], "battery": data["savings_battery"], "total": data["savings_total"]})
        return {**data, **extra}


# --- planner (M5, SPEC-planner §4) ------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class ZephyrPlanSensorDescription(SensorEntityDescription):
    value_fn: Callable[[PlanRunner, PlanOutcome], StateValue | datetime]
    attrs_fn: Callable[[PlanRunner, PlanOutcome], dict[str, Any] | None] = lambda r, o: None


def _plan_action_attrs(runner: PlanRunner, outcome: PlanOutcome) -> dict[str, Any]:
    return {
        "code": outcome.action.value,
        "blocks": [b.as_dict() for b in outcome.blocks[:24]],
        "timeline": outcome.timeline(),
        "indicative_from": None if outcome.indicative_from is None else outcome.indicative_from.isoformat(),
        "shadow": True,
    }


def _round(value: float, digits: int = 2) -> float:
    return round(value, digits)


PLAN_SENSORS: tuple[ZephyrPlanSensorDescription, ...] = (
    ZephyrPlanSensorDescription(
        key="plan_action",
        device_class=SensorDeviceClass.ENUM,
        options=list(ACTION_KEYS.values()),
        value_fn=lambda r, o: ACTION_KEYS[o.action],
        attrs_fn=_plan_action_attrs,
    ),
    ZephyrPlanSensorDescription(
        key="plan_state",
        device_class=SensorDeviceClass.ENUM,
        options=list(PlanState.ALL),
        value_fn=lambda r, o: o.state,
        attrs_fn=lambda r, o: {
            "no_prices_since": None if o.no_prices_since is None else o.no_prices_since.isoformat(),
            "buffer": o.buffer,
            "buffer_not_refilled": r.buffer_alert is not None,
        },
    ),
    ZephyrPlanSensorDescription(
        key="plan_reason",
        value_fn=lambda r, o: reason(o, str(r.hass.config.language or "en"), dt_util.get_default_time_zone())[:255],
    ),
    ZephyrPlanSensorDescription(
        key="planned_grid_charge",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda r, o: _round(o.planned_grid_charge_kwh, 3),
        attrs_fn=lambda r, o: {"cost": _round(o.planned_grid_charge_cost)},
    ),
    ZephyrPlanSensorDescription(
        key="planned_export",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda r, o: _round(o.planned_export_kwh, 3),
        attrs_fn=lambda r, o: {"revenue": _round(o.planned_export_revenue)},
    ),
    ZephyrPlanSensorDescription(
        key="battery_empty_at",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda r, o: o.empty_at,
    ),
    ZephyrPlanSensorDescription(
        key="plan_calculated_at",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda r, o: o.calculated_at,
        attrs_fn=lambda r, o: {"duration_s": round(o.duration_s, 3), "expected_cost": _round(o.expected_cost, 3)},
    ),
)


class ZephyrPlanSensor(InstallationIds, SensorEntity):
    """What the planner would do (shadow: calculated and shown, not carried out yet)."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _unrecorded_attributes = frozenset({"blocks", "timeline"})
    entity_description: ZephyrPlanSensorDescription

    def __init__(self, runner: PlanRunner, entry: ZephyrConfigEntry, description: ZephyrPlanSensorDescription) -> None:
        self._runner = runner
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_translation_key = description.key
        self.entity_id = f"sensor.zephyr_{description.key}"
        self._attr_device_info = installation_device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._runner.async_add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return self._runner.outcome is not None

    @property
    def native_value(self) -> Any:
        outcome = self._runner.outcome
        return None if outcome is None else self.entity_description.value_fn(self._runner, outcome)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        outcome = self._runner.outcome
        return None if outcome is None else self.entity_description.attrs_fn(self._runner, outcome)


# --- own energy counters (SPEC-tellers T1) ---------------------------------------

ENERGY_SET_SENSORS: dict[str, tuple[str, bool]] = {
    "charged": ("energy_charged", False),
    "discharged": ("energy_discharged", False),
    "solar": ("solar_energy", False),
    "offgrid": ("offgrid_energy", True),
    "dc_charged": ("dc_energy_charged", True),
    "dc_discharged": ("dc_energy_discharged", True),
    "grid_input": ("grid_input_energy", True),
    "output_home": ("output_home_energy", True),
}
"""Counter → (entity key, diagnostic and disabled by default)."""

ENERGY_TOTALS: dict[str, str] = {"charged": "energy_charged", "discharged": "energy_discharged", "solar": "solar_energy"}


class _EnergySensorBase(SensorEntity):
    _unrecorded_attributes = frozenset({"estimated_kwh", "last_gap"})
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 2
    _attr_should_poll = False
    _energy: EnergyRecorder
    _last_value: float | None = None

    def _value(self) -> float | None:
        raise NotImplementedError

    @property
    def native_value(self) -> float | None:
        value = self._value()
        return None if value is None else round(value, 3)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._energy.async_add_listener(self._handle_energy))

    @callback
    def _handle_energy(self) -> None:
        value = self.native_value
        if value != self._last_value:  # write only when the rounded state moves (recorder)
            self._last_value = value
            self.async_write_ha_state()


class ZephyrSetEnergySensor(ZephyrSetEntity, _EnergySensorBase):
    """An own energy counter of one set."""

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry, energy: EnergyRecorder, counter: str) -> None:
        key, diagnostic = ENERGY_SET_SENSORS[counter]
        super().__init__(coordinator, entry, key, "sensor")
        self._energy = energy
        self._counter = counter
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False

    @property
    def available(self) -> bool:
        return self._value() is not None

    def _value(self) -> float | None:
        return self._energy.set_kwh(self.coordinator.serial, self._counter)

    @callback
    def _handle_coordinator_update(self) -> None:
        """The counters, not the coordinator, decide when to write."""

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        counter = self._energy.counters.sets.get(self.coordinator.serial)
        if counter is None:
            return None
        attrs: dict[str, Any] = {"estimated_kwh": round(counter.estimated[self._counter], 3)}
        if counter.gaps:
            attrs["last_gap"] = counter.gaps[-1]
        return attrs


class ZephyrEnergyTotalSensor(InstallationIds, _EnergySensorBase):
    """An own energy counter of the installation: the increases of all sets."""

    _attr_has_entity_name = True

    def __init__(self, energy: EnergyRecorder, entry: ZephyrConfigEntry, counter: str) -> None:
        key = ENERGY_TOTALS[counter]
        self._energy = energy
        self._counter = counter
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self.entity_id = f"sensor.zephyr_{key}"
        self._attr_device_info = installation_device(entry)

    def _value(self) -> float | None:
        return self._energy.counters.totals[self._counter]


# --- packs and cycles (OPDRACHT-sensoren-pack-cycli) -------------------------------------


@dataclass(frozen=True, kw_only=True)
class PackSensorKind:
    key: str
    value_fn: Callable[[PackReport], float | None]
    unit: str
    device_class: SensorDeviceClass | None = None
    precision: int | None = None
    diagnostic: bool = False


PACK_SENSORS: tuple[PackSensorKind, ...] = (
    PackSensorKind(key="soc", value_fn=lambda p: p.soc, unit=PERCENTAGE, device_class=SensorDeviceClass.BATTERY, precision=0),
    PackSensorKind(
        key="temperature", value_fn=lambda p: p.max_temperature, unit=UnitOfTemperature.CELSIUS, device_class=SensorDeviceClass.TEMPERATURE
    ),
    PackSensorKind(
        key="cell_min",
        value_fn=lambda p: p.cell_voltage_min,
        unit=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        precision=3,
        diagnostic=True,
    ),
    PackSensorKind(
        key="cell_max",
        value_fn=lambda p: p.cell_voltage_max,
        unit=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        precision=3,
        diagnostic=True,
    ),
    PackSensorKind(
        key="cell_delta",
        value_fn=lambda p: (
            None if p.cell_voltage_min is None or p.cell_voltage_max is None else round((p.cell_voltage_max - p.cell_voltage_min) * 1000)
        ),
        unit=UnitOfElectricPotential.MILLIVOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        diagnostic=True,
    ),
)


def _add_pack_sensors(
    coordinator: SetCoordinator, entry: ZephyrConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback, subentry_id: str
) -> None:
    """Sensors per pack, also for a pack that turns up later (a removed pack goes unavailable)."""
    known: set[str] = set()

    @callback
    def add_new() -> None:
        data = coordinator.data
        report = data.report if data is not None else None
        if report is None:
            return
        new = [(i + 1, p.serial) for i, p in enumerate(report.packs) if p.serial and p.serial not in known]
        if not new:
            return
        known.update(serial for _, serial in new)
        async_add_entities(
            [ZephyrPackSensor(coordinator, entry, serial, number, kind) for number, serial in new for kind in PACK_SENSORS],
            config_subentry_id=subentry_id,
        )

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


class ZephyrPackSensor(ZephyrSetEntity, SensorEntity):
    """One value of one battery pack, under the device of its set. Unique on the pack's serial, so
    it keeps its entity when the order of ``packData`` changes; the number is the order at first sight."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry, serial: str, number: int, kind: PackSensorKind) -> None:
        super().__init__(coordinator, entry, f"pack_{kind.key}", "sensor")
        self._serial = serial
        self._kind = kind
        self._attr_unique_id = f"{serial}_{kind.key}"
        self.entity_id = f"sensor.zephyr_set_{coordinator.number}_pack_{number}_{kind.key}"
        self._attr_translation_placeholders = {"pack": str(number)}
        self._attr_native_unit_of_measurement = kind.unit
        self._attr_device_class = kind.device_class
        self._attr_suggested_display_precision = kind.precision
        self._attr_extra_state_attributes = {"pack": number, "serial_end": f"…{serial[-4:]}"}
        if kind.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False
        self._written: tuple[bool, float | None] | None = None

    def _pack(self) -> PackReport | None:
        data = self.coordinator.data
        report = data.report if data is not None else None
        if report is None:
            return None
        return next((p for p in report.packs if p.serial == self._serial), None)

    @property
    def available(self) -> bool:
        return super().available and self._pack() is not None

    @property
    def native_value(self) -> float | None:
        pack = self._pack()
        return None if pack is None else self._kind.value_fn(pack)

    @callback
    def _handle_coordinator_update(self) -> None:
        state = (self.available, self.native_value)
        if state != self._written:  # write only on a change (recorder)
            self._written = state
            super()._handle_coordinator_update()


def _cycles_of(coordinator: SetCoordinator, runtime: ZephyrRuntime, energy: EnergyRecorder, entry: ZephyrConfigEntry) -> Cycles | None:
    """Delivered on the battery side when the set reports it, else on the AC side."""
    data = coordinator.data
    capacity = data.capacity.capacity_kwh if data is not None and data.capacity is not None else 0.0
    dc = energy.set_kwh(coordinator.serial, "dc_discharged")
    delivered = dc if dc else energy.set_kwh(coordinator.serial, "discharged")
    settings = runtime.control.engine.settings if runtime.control is not None else None
    if settings is None:
        return None
    subentry = entry.subentries.get(coordinator.subentry_id)
    offset = float((subentry.data if subentry is not None else {}).get(CONF_SET_CYCLES_BEFORE) or 0.0)
    return set_cycles(delivered, capacity, settings.min_soc, settings.max_soc, offset)


def _cycles_attrs(cycles: Cycles | None) -> dict[str, Any] | None:
    if cycles is None:
        return None
    return {
        "delivered_kwh": round(cycles.delivered_kwh, 3),
        "usable_kwh": round(cycles.usable_kwh, 3),
        "offset": round(cycles.offset, 1),
    }


class _CyclesBase(SensorEntity):
    _attr_state_class = SensorStateClass.TOTAL  # not total_increasing: a new min/max SOC may lower it a little
    _attr_suggested_display_precision = 1
    _attr_should_poll = False
    _energy: EnergyRecorder
    _last: float | None = None

    def _cycles(self) -> Cycles | None:
        raise NotImplementedError

    @property
    def native_value(self) -> float | None:
        cycles = self._cycles()
        value = None if cycles is None else cycles.value
        return None if value is None else round(value, 2)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return _cycles_attrs(self._cycles())

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._energy.async_add_listener(self._handle_energy))

    @callback
    def _handle_energy(self) -> None:
        value = self.native_value
        if value != self._last:
            self._last = value
            self.async_write_ha_state()


class ZephyrSetCyclesSensor(ZephyrSetEntity, _CyclesBase):
    """Cycles of one set: delivered ÷ usable capacity, plus the cycles before ZEPHYR."""

    def __init__(self, coordinator: SetCoordinator, entry: ZephyrConfigEntry, runtime: ZephyrRuntime, energy: EnergyRecorder) -> None:
        super().__init__(coordinator, entry, "cycles", "sensor")
        self._runtime = runtime
        self._energy = energy
        self._entry = entry

    def _cycles(self) -> Cycles | None:
        return _cycles_of(self.coordinator, self._runtime, self._energy, self._entry)

    @property
    def available(self) -> bool:
        return self._cycles() is not None

    @callback
    def _handle_coordinator_update(self) -> None:
        """The counters, not the coordinator, decide when to write."""


class ZephyrCyclesTotalSensor(InstallationIds, _CyclesBase):
    """Cycles of the whole battery, weighted over the sets by their usable capacity."""

    _attr_has_entity_name = True

    def __init__(self, runtime: ZephyrRuntime, energy: EnergyRecorder, entry: ZephyrConfigEntry) -> None:
        self._runtime = runtime
        self._energy = energy
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_cycles"
        self._attr_translation_key = "cycles_total"
        self.entity_id = "sensor.zephyr_cycles"
        self._attr_device_info = installation_device(entry)

    def _cycles(self) -> Cycles | None:
        sets = [
            c
            for c in (_cycles_of(k, self._runtime, self._energy, self._entry) for k in self._runtime.coordinators.values())
            if c is not None
        ]
        return total_cycles(sets)


# --- planned appliances (B36) ------------------------------------------------------------


class ZephyrAppliancePlannedSensor(ZephyrApplianceEntity, SensorEntity):
    """Number of planned runs; attributes: windows and expected energy."""

    _unrecorded_attributes = frozenset({MATCH_ALL})

    _attr_icon = "mdi:washing-machine"

    @property
    def native_value(self) -> int:
        return len(self.manager.runs_of(self.appliance.id))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        runs = self.manager.runs_of(self.appliance.id)
        return {
            "windows": [[r.window_start.isoformat(), r.window_end.isoformat()] for r in runs],
            "kwh_per_run": round(sum(self.appliance.profile()) / 60000, 3),
            "minutes": len(self.appliance.profile()),
            "profile": self.appliance.profile_source,
            "runs_seen": len(self.appliance.runs),
        }


class ZephyrApplianceBestStartSensor(ZephyrApplianceEntity, SensorEntity):
    """Advised start of the next planned run."""

    _unrecorded_attributes = frozenset({MATCH_ALL})

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:clock-start"

    def _next(self) -> Any:
        runs = [r for r in self.manager.runs_of(self.appliance.id) if r.best_start is not None]
        return min(runs, key=lambda r: r.best_start or r.window_start) if runs else None

    @property
    def native_value(self) -> datetime | None:
        run = self._next()
        return None if run is None else run.best_start

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        run = self._next()
        if run is None:
            return None
        return {**run.details, "starts": [r.best_start.isoformat() for r in self.manager.runs_of(self.appliance.id) if r.best_start]}
