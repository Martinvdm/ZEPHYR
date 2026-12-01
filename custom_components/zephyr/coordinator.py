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
    CONF_SET_NAME,
    CONF_SET_PHASE,
    DOMAIN,
    LOGGER,
    SCAN_INTERVAL_IDLE,
)
from .core.client import ZendureClient, ZendureError
from .core.device_table import CapacityResult, model_info, set_capacity
from .core.health import SetHealth
from .core.models import AcMode, SetReport, SetStatus
from .core.totals import SetSnapshot
from .core.zensdk import ZenSdkError, derive_status, parse_report

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry, ConfigSubentry


HISTORY_EVERY_S: Final = 30.0
HISTORY_ROWS: Final = 2880
"""24 hours of rows every 30 s."""
HISTORY_COLUMNS: Final = ("time", "soc", "battery_w", "solar_w", "ac_mode", "input_limit", "output_limit", "zephyr_w")
"""``zephyr_w``: the setpoint ZEPHYR gives this set (in shadow mode: what it would give, M7b)."""
EVENTS_KEPT: Final = 100
REACHED_SHARE: Final = 0.5
"""A new limit counts as reached when the set charges or delivers at least this share of it."""
REACHED_MIN_W: Final = 50
"""Limits below this are 'off': no start to time."""
REACHED_WAIT_S: Final = 60.0
"""After this long without reaching the limit: a 'not_reached' event."""


@dataclass(frozen=True, slots=True)
class SetData:
    """Latest known state of one set."""

    report: SetReport | None
    raw: Mapping[str, Any] | None
    capacity: CapacityResult | None
    status: SetStatus
    online: bool
    serial_mismatch: bool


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
        self.history: deque[list[Any]] = deque(maxlen=HISTORY_ROWS)
        """M7a: per HISTORY_EVERY_S a row (time, SOC, AC power + charging, solar, acMode, in/out
        limit), the last 24 h: how another controller spreads power over the sets (diagnostics)."""
        self._history_at: float | None = None
        self.name_own: str | None = subentry.data.get(CONF_SET_NAME) or None
        self.phase: str | None = subentry.data.get(CONF_SET_PHASE) or None
        self.events: deque[list[Any]] = deque(maxlen=EVENTS_KEPT)
        """Per set, as it happens: [monotonic time, kind, details]. Kinds: ``limit`` (inputLimit,
        outputLimit or acMode changed: the commands of whoever steers), ``reached`` (first read
        with at least half the new limit, ``after_s`` = measured start time), ``not_reached``,
        ``standby`` and ``wake``. For tuning the distributor (OPDRACHT-sets-naam-fase §4)."""
        self._pending: dict[str, Any] | None = None
        self.zephyr_w: int | None = None
        """Last setpoint of ZEPHYR for this set (set by the control loop)."""
        self._last_status: SetStatus | None = None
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
                self._last_report = report
                self._last_raw = raw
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
                        ]
                    )
                if not self.product:
                    self.product = report.product
        self.health.check_stale(now)
        data = self._build(mismatch)
        self._watch_standby(now, data.status)
        return data

    @property
    def unknown_pack_issue_id(self) -> str:
        return f"unknown_pack_{self.subentry_id}"

    def _build(self, mismatch: bool) -> SetData:
        report = self._last_report
        capacity = set_capacity(report, self.capacity_override) if report else None
        if report is not None and capacity is not None:
            self._update_unknown_pack_issue(report, capacity)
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
            offline_since=self.health.offline_since,
            last_success=self.health.last_success,
        )


def unknown_pack_details(report: SetReport, capacity: CapacityResult) -> list[dict[str, Any]]:
    """Type and serial prefix of the packs ZEPHYR does not recognise (no full serial numbers)."""
    unknown = set(capacity.unknown_packs)
    return [{"pack_type": p.pack_type, "serial_prefix": p.serial[:4]} for p in report.packs if p.serial in unknown]
