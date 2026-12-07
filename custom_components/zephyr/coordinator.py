"""Reading one set: a DataUpdateCoordinator per set."""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any, Final, cast

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CAPACITY_OVERRIDE,
    CONF_HOST,
    CONF_NUMBER,
    CONF_PRODUCT,
    CONF_SERIAL,
    CONF_SET_GROUP,
    CONF_SET_MAX_CHARGE,
    CONF_SET_MAX_DELIVER,
    CONF_SET_MIN_SOC,
    CONF_SET_NAME,
    CONF_SET_PHASE,
    CONF_SET_USE,
    DOMAIN,
    LOGGER,
    SCAN_INTERVAL_IDLE,
)
from .core.client import ZendureClient, ZendureError
from .core.device_table import CapacityResult, model_info, set_capacity
from .core.field_watch import FieldWatch
from .core.health import SetHealth
from .core.models import AcMode, SetReport, SetStatus
from .core.totals import SetSnapshot
from .core.zensdk import ZenSdkError, derive_status, parse_report

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry, ConfigSubentry


HISTORY_EVERY_S: Final = 30.0
HISTORY_ROWS: Final = 2880
"""24 hours of rows every 30 s."""
HISTORY_COLUMNS: Final = (
    "time",
    "soc",
    "battery_w",
    "solar_w",
    "ac_mode",
    "input_limit",
    "output_limit",
    "zephyr_w",
    "inv_temp_c",
    "pack_temp_max_c",
)
"""Rows stored before 0.8.242 have no temperatures (OPDRACHT-set-vermogen-temperatuur §2.1)."""
TEMP_DAYS: Final = 7
"""``zephyr_w``: the setpoint ZEPHYR gives this set (in shadow mode: what it would give, M7b)."""
EVENTS_KEPT: Final = 100
REACHED_SHARE: Final = 0.5
"""A new limit counts as reached when the set charges or delivers at least this share of it."""
REACHED_MIN_W: Final = 50
"""Limits below this are 'off': no start to time."""
REACHED_WAIT_S: Final = 60.0
"""After this long without reaching the limit: a 'not_reached' event."""


@dataclass(frozen=True, slots=True)
class SetOwn:
    """The settings of one set (subentry data)."""

    use: bool = True
    max_charge: int | None = None
    max_deliver: int | None = None
    min_soc: float | None = None
    group: str | None = None
    """The circuit the user put the set on (A–D); None: by its phase."""

    @classmethod
    def from_data(cls, data: Mapping[str, Any]) -> SetOwn:
        def watts(key: str) -> int | None:
            try:
                value = int(float(data[key]))
            except (KeyError, TypeError, ValueError):
                return None
            return value if value > 0 else None

        try:
            min_soc = float(data[CONF_SET_MIN_SOC]) if data.get(CONF_SET_MIN_SOC) is not None else None
        except (TypeError, ValueError):
            min_soc = None
        group = data.get(CONF_SET_GROUP)
        return cls(
            bool(data.get(CONF_SET_USE, True)),
            watts(CONF_SET_MAX_CHARGE),
            watts(CONF_SET_MAX_DELIVER),
            min_soc,
            str(group) if isinstance(group, str) and group else None,
        )

    def view(self) -> dict[str, Any]:
        return {
            "use": self.use,
            "max_charge": self.max_charge,
            "max_deliver": self.max_deliver,
            "min_soc": self.min_soc,
            "group": self.group,
        }


@dataclass(frozen=True, slots=True)
class SetData:
    """Latest known state of one set."""

    report: SetReport | None
    raw: Mapping[str, Any] | None
    capacity: CapacityResult | None
    status: SetStatus
    online: bool
    serial_mismatch: bool


PACKS_STABLE = 300.0
"""s a different pack count must hold before it counts (a pack can drop out of a report briefly)."""


class SetCoordinator(DataUpdateCoordinator[SetData]):
    """Reads ``/properties/report`` of one set and keeps the last good report.

    Never raises from an update: a set that does not answer becomes
    offline after a few attempts (core.health) without blocking other sets.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry[Any], subentry: ConfigSubentry) -> None:
        self.subentry_id = subentry.subentry_id
        self.number: int = int(subentry.data[CONF_NUMBER])
        self.serial: str = str(subentry.data[CONF_SERIAL])
        self.product: str = str(subentry.data.get(CONF_PRODUCT, ""))
        self.host: str = str(subentry.data[CONF_HOST])
        override = subentry.data.get(CONF_CAPACITY_OVERRIDE)
        self.capacity_override: float | None = float(override) if override else None
        self.client = ZendureClient(self.host, async_get_clientsession(hass))
        self.health = SetHealth()
        self._last_report: SetReport | None = None
        self.report_changed_at: float | None = None
        """Monotonic time the set's own report changed last (its ``timestamp`` or AC power):
        a read can bring the same values again, so this is how old the content is."""
        self._last_raw: Mapping[str, Any] | None = None
        self._unknown_issue_shown: bool | None = None  # None: not checked since start
        self._packs: tuple[int, float] | None = None
        """(pack count, capacity kWh) last accepted; None until the first report after the start."""
        self._packs_candidate: tuple[tuple[int, float], float] | None = None
        """A different (count, kWh) and since when: accepted after ``PACKS_STABLE`` s."""
        self.history: deque[list[Any]] = deque(maxlen=HISTORY_ROWS)
        """M7a: per HISTORY_EVERY_S a row (time, SOC, AC power + charging, solar, acMode, in/out
        limit), the last 24 h: how another controller spreads power over the sets (diagnostics)."""
        self._history_at: float | None = None
        self.temp_days: dict[str, list[float | None]] = {}
        self.field_watch = FieldWatch()
        """Fields of firmware 2.0.5+ whose meaning is unknown: their changes (BEVINDING-firmware-210)."""
        """Per local day the highest inverter and pack temperature (°C), the last ``TEMP_DAYS`` days."""
        self.name_own: str | None = subentry.data.get(CONF_SET_NAME) or None
        self.phase: str | None = subentry.data.get(CONF_SET_PHASE) or None
        self.own: SetOwn = SetOwn.from_data(subentry.data)
        """Per set: *Set gebruiken*, own maximum and own minimum SOC (OPDRACHT-verdeler-opties §1)."""
        self.events: deque[list[Any]] = deque(maxlen=EVENTS_KEPT)
        """Per set, as it happens: [monotonic time, kind, details]. Kinds: ``limit`` (inputLimit,
        outputLimit or acMode changed: the commands of whoever steers), ``reached`` (first read
        with at least half the new limit, ``after_s`` = measured start time), ``not_reached``,
        ``standby`` and ``wake``. For tuning the distributor (OPDRACHT-sets-naam-fase §4)."""
        self._pending: dict[str, Any] | None = None
        self.zephyr_w: int | None = None
        """Last setpoint of ZEPHYR for this set (set by the control loop)."""
        self._last_status: SetStatus | None = None
        self.max_limits: tuple[int | None, int | None] | None = None
        """Last reported (chargeMaxLimit, inverseMaxPower). ZEPHYR never writes them: a change is
        someone else's (OPDRACHT-setgrenzen-melding §1). Kept in the shadow store over a restart."""
        self.limit_changed_at: str | None = None
        """UTC ISO time of the last change of those limits, or None."""
        self.limit_previous: dict[str, int | None] = {}
        """The values before the last change, per changed limit (``charge``/``deliver``): "was 1000 W"."""
        self._max_zero_shown: bool | None = None
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=f"ZEPHYR set {self.number}",
            update_interval=timedelta(seconds=SCAN_INTERVAL_IDLE),
            always_update=True,
        )

    @property
    def model_name(self) -> str:
        info = model_info(self.product)
        return info.name if info else self.product or "Zendure"

    @property
    def display_name(self) -> str:
        """The own name, or "Set {n}"."""
        return self.name_own or f"Set {self.number}"

    def _watch_events(self, now: float, old: SetReport | None, report: SetReport) -> None:
        """Limit changes, the moment they are reached (start time) and standby changes."""
        if old is not None and (old.input_limit, old.output_limit, old.ac_mode) != (
            report.input_limit,
            report.output_limit,
            report.ac_mode,
        ):
            self.events.append(
                [
                    now,
                    "limit",
                    {
                        "ac_mode": None if report.ac_mode is None else int(report.ac_mode),
                        "input": [old.input_limit, report.input_limit],
                        "output": [old.output_limit, report.output_limit],
                    },
                ]
            )
            target = report.input_limit if report.ac_mode == AcMode.CHARGE else report.output_limit
            self._pending = (
                {"at": now, "ac_mode": report.ac_mode, "target": target} if target is not None and target >= REACHED_MIN_W else None
            )
        pending = self._pending
        if pending is None:
            return
        charging = pending["ac_mode"] == AcMode.CHARGE
        power = (report.grid_input_power if charging else report.output_home_power) or 0.0
        if power >= REACHED_SHARE * pending["target"]:
            self.events.append([now, "reached", {"after_s": round(now - pending["at"], 1), "w": round(power)}])
            self._pending = None
        elif now - pending["at"] >= REACHED_WAIT_S:
            self.events.append([now, "not_reached", {"target": pending["target"], "w": round(power)}])
            self._pending = None

    def _watch_max_limits(self, now: float, report: SetReport) -> None:
        """A changed maximum (by Gielz, a proxy or the Zendure app): an event, a log line and a new plan."""
        new = (report.charge_max_limit, report.inverse_max_power)
        old = self.max_limits
        self.max_limits = new
        if old is None or old == new:
            return
        self._max_limit_changed(now, old, new)

    def restore_max_limits(
        self, saved: list[int | None] | None, changed_at: str | None, previous: dict[str, int | None] | None = None
    ) -> None:
        """The limits from before a restart: a change during the restart is seen too."""
        if not saved or len(saved) != 2:
            return
        self.limit_changed_at = self.limit_changed_at or changed_at
        self.limit_previous = self.limit_previous or dict(previous or {})
        old = (saved[0], saved[1])
        if self.max_limits is None:
            self.max_limits = old
        elif self.max_limits != old:
            self._max_limit_changed(time.monotonic(), old, self.max_limits)

    def _max_limit_changed(self, now: float, old: tuple[int | None, int | None], new: tuple[int | None, int | None]) -> None:
        details: dict[str, list[int | None]] = {}
        if old[0] != new[0]:
            details["charge"] = [old[0], new[0]]
        if old[1] != new[1]:
            details["deliver"] = [old[1], new[1]]
        self.events.append([now, "max_limit", details])
        self.limit_previous = {kind: values[0] for kind, values in details.items()}
        self.limit_changed_at = dt_util.utcnow().isoformat(timespec="seconds")
        LOGGER.info("Set %s: maximum changed by another system: %s", self.number, details)
        runtime = getattr(self.config_entry, "runtime_data", None) if self.config_entry is not None else None
        control = getattr(runtime, "control", None)
        if control is not None:
            control.log_max_limit(self.number, details)
        planner = getattr(runtime, "planner", None)
        if planner is not None:
            planner.async_request("settings")  # plan with the new power (§4)

    def _update_max_zero_issue(self, report: SetReport) -> None:
        """Charging blocked by a maximum of 0 W: the planner would plan charging that never happens."""
        zero = report.charge_max_limit == 0
        if zero == self._max_zero_shown:
            return
        self._max_zero_shown = zero
        if not zero:
            ir.async_delete_issue(self.hass, DOMAIN, self.max_zero_issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self.max_zero_issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="set_max_charge_zero",
            translation_placeholders={"number": str(self.number)},
        )

    @property
    def max_zero_issue_id(self) -> str:
        return f"set_max_charge_zero_{self.subentry_id}"

    def power_limits(self) -> dict[str, dict[str, int | None]] | None:
        """Reported maximum next to the model's (§2): lower can be on purpose, so information only."""
        report = self._last_report
        if report is None:
            return None
        info = model_info(report.product or self.product)
        return {
            "charge": {"reported": report.charge_max_limit, "model": info.max_charge_power if info else None},
            "deliver": {"reported": report.inverse_max_power, "model": info.max_deliver_power if info else None},
        }

    def _watch_standby(self, now: float, status: SetStatus) -> None:
        if status == SetStatus.OFFLINE:
            return
        last = self._last_status
        self._last_status = status
        if last is None or (last == SetStatus.STANDBY) == (status == SetStatus.STANDBY):
            return
        self.events.append([now, "standby" if status == SetStatus.STANDBY else "wake", {}])

    @property
    def mismatch_issue_id(self) -> str:
        return f"serial_mismatch_{self.subentry_id}"

    def _update_unknown_pack_issue(self, report: SetReport, capacity: CapacityResult) -> None:
        if capacity.complete:
            # Also after a restart: the issue may still be stored from before.
            if self._unknown_issue_shown is not False:
                ir.async_delete_issue(self.hass, DOMAIN, self.unknown_pack_issue_id)
                self._unknown_issue_shown = False
            return
        if self._unknown_issue_shown:
            return
        packs = ", ".join(f"{d['serial_prefix']}… (packType {d['pack_type']})" for d in unknown_pack_details(report, capacity))
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self.unknown_pack_issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="unknown_pack",
            translation_placeholders={"number": str(self.number), "packs": packs},
        )
        self._unknown_issue_shown = True

    async def _async_update_data(self) -> SetData:
        now = time.monotonic()
        mismatch = False
        try:
            raw = await self.client.get_report_raw()
            report = parse_report(raw)
        except (ZendureError, ZenSdkError) as err:
            self.health.record_failure(now, str(err))
            LOGGER.debug("Set %s not readable: %s", self.number, err)
        else:
            if report.serial != self.serial:
                mismatch = True
                self.health.record_failure(now, "different serial number")
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    self.mismatch_issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key="serial_mismatch",
                    translation_placeholders={"number": str(self.number), "host": self.host},
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, self.mismatch_issue_id)
                self.health.record_success(now)
                old = self._last_report
                if old is None or (old.timestamp, old.grid_input_power, old.output_home_power) != (
                    report.timestamp,
                    report.grid_input_power,
                    report.output_home_power,
                ):
                    self.report_changed_at = now
                self._watch_events(now, old, report)
                self._watch_max_limits(now, report)
                self._update_max_zero_issue(report)
                self._last_report = report
                self._last_raw = raw
                self.field_watch.observe(
                    raw,
                    {
                        "ac_mode": None if report.ac_mode is None else int(report.ac_mode),
                        "pack_state": None if report.pack_state is None else int(report.pack_state),
                        "power": round(report.battery_power_ac),
                        "soc": round(report.soc, 1),
                        "limits": [report.input_limit, report.output_limit],
                        "inv_temp_c": report.enclosure_temperature,
                        "pack_temp_c": report.max_pack_temperature,
                    },
                    now,
                    dt_util.utcnow().isoformat(timespec="seconds"),
                )
                if self._history_at is None or now - self._history_at >= HISTORY_EVERY_S:
                    self._history_at = now
                    self.history.append(
                        [
                            dt_util.utcnow().isoformat(timespec="seconds"),
                            round(report.soc, 1),
                            round(report.battery_power_ac),
                            round(report.solar_power),
                            None if report.ac_mode is None else int(report.ac_mode),
                            report.input_limit,
                            report.output_limit,
                            self.zephyr_w,
                            report.enclosure_temperature,
                            report.max_pack_temperature,
                        ]
                    )
                self._note_temps(report.enclosure_temperature, report.max_pack_temperature)
                if not self.product and report.product:
                    self.product = report.product
                    # MEET-W9 §7.1.4: the model's smallest power, now that the model is known.
                    runtime = getattr(self.config_entry, "runtime_data", None) if self.config_entry is not None else None
                    control = getattr(runtime, "control", None)
                    if control is not None:
                        control.refresh_min_power()
        self.health.check_stale(now)
        data = self._build(mismatch)
        self._watch_standby(now, data.status)
        return data

    def restore_temp_days(self, saved: Any) -> None:
        """The days from before a restart of HA; a day already noted since keeps its own highest values."""
        if not isinstance(saved, Mapping):
            return
        for day, row in saved.items():
            if not isinstance(row, list) or len(row) != 2:
                continue
            current = self.temp_days.get(str(day))
            if current is None:
                self.temp_days[str(day)] = [row[0], row[1]]
            else:
                self.temp_days[str(day)] = [
                    max((v for v in (current[i], row[i]) if isinstance(v, int | float)), default=None) for i in range(2)
                ]
        for old in sorted(self.temp_days)[:-TEMP_DAYS]:
            del self.temp_days[old]

    def _note_temps(self, inverter: float | None, pack: float | None) -> None:
        day = dt_util.now().date().isoformat()
        row = self.temp_days.setdefault(day, [None, None])
        for i, value in enumerate((inverter, pack)):
            if value is not None and (row[i] is None or value > row[i]):  # type: ignore[operator]
                row[i] = value
        for old in sorted(self.temp_days)[:-TEMP_DAYS]:
            del self.temp_days[old]

    @property
    def unknown_pack_issue_id(self) -> str:
        return f"unknown_pack_{self.subentry_id}"

    @property
    def pack_issue_id(self) -> str:
        return f"pack_added_capacity_fixed_{self.subentry_id}"

    def _watch_packs(self, report: SetReport, now: float) -> None:
        """A pack added or removed: a set event and a log line, and a repair when a pack came while
        the capacity is filled in by hand (the override wins, so the new pack would not count).
        A different count must hold ``PACKS_STABLE`` s: a pack can drop out of a report for a moment."""
        seen = (report.pack_count, set_capacity(report).capacity_kwh)
        if self._packs is None:
            self._packs = seen
            ir.async_delete_issue(self.hass, DOMAIN, self.pack_issue_id)
            return
        if seen == self._packs:
            self._packs_candidate = None
            return
        if self._packs_candidate is None or self._packs_candidate[0] != seen:
            self._packs_candidate = (seen, now)
            return
        if now - self._packs_candidate[1] < PACKS_STABLE:
            return
        (old_count, old_kwh), (count, kwh) = self._packs, seen
        self._packs, self._packs_candidate = seen, None
        details = {"packs": [old_count, count], "kwh": [round(old_kwh, 2), round(kwh, 2)]}
        self.events.append([now, "packs", details])
        LOGGER.info("Set %s: %s → %s packs, %.2f → %.2f kWh", self.number, old_count, count, old_kwh, kwh)
        runtime = getattr(self.config_entry, "runtime_data", None) if self.config_entry is not None else None
        control = getattr(runtime, "control", None)
        if control is not None:
            control.log_packs(self.number, details)
        planner = getattr(runtime, "planner", None)
        if planner is not None:
            planner.async_request("settings")  # plan with the new capacity
        if self.capacity_override is not None and count > old_count:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self.pack_issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="pack_added_capacity_fixed",
                translation_placeholders={
                    "number": str(self.number),
                    "old": str(old_count),
                    "new": str(count),
                    "override": f"{self.capacity_override:g}",
                    "measured": f"{kwh:g}",
                },
            )
        elif count < old_count:
            ir.async_delete_issue(self.hass, DOMAIN, self.pack_issue_id)

    def _build(self, mismatch: bool) -> SetData:
        report = self._last_report
        capacity = set_capacity(report, self.capacity_override) if report else None
        if report is not None and capacity is not None:
            self._update_unknown_pack_issue(report, capacity)
            if self.health.online and not mismatch:
                self._watch_packs(report, time.monotonic())
        online = self.health.online and not mismatch
        if not online or report is None:
            status = SetStatus.OFFLINE
        else:
            # Read-only milestone: use the SOC limits stored on the set itself.
            status = derive_status(report, report.min_soc or 0.0, report.max_soc or 100.0)
        return SetData(
            report=report,
            raw=self._last_raw,
            capacity=capacity,
            status=status,
            online=online,
            serial_mismatch=mismatch,
        )

    def snapshot(self) -> SetSnapshot:
        data = cast("SetData | None", self.data)  # None before the first refresh
        if data is None:
            return SetSnapshot(report=None, capacity_kwh=0.0, online=False)
        return SetSnapshot(
            report=data.report,
            capacity_kwh=data.capacity.capacity_kwh if data.capacity else 0.0,
            online=data.online,
            enabled=self.own.use,
            offline_since=self.health.offline_since,
            last_success=self.health.last_success,
        )


def unknown_pack_details(report: SetReport, capacity: CapacityResult) -> list[dict[str, Any]]:
    """Type and serial prefix of the packs ZEPHYR does not recognise (no full serial numbers)."""
    unknown = set(capacity.unknown_packs)
    return [{"pack_type": p.pack_type, "serial_prefix": p.serial[:4]} for p in report.packs if p.serial in unknown]
