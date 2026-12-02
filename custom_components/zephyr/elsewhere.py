"""The same set in another integration (scan #6, repair issue and diagnostics).

ZEPHYR is the only captain of a set only when nothing else writes to it. A device of another
integration (the fork, the official Zendure integration, a proxy) with the serial number of one
of ZEPHYR's sets is a second writer. Found through HA's device registry; a device that is
disabled, or whose integration is disabled, does not count.

Shadow mode is meant to run next to another system, so there it is only in the diagnostics; live
is refused while it lasts (``live_blockers``). Only when it turns up while ZEPHYR is live, the
user gets a repair (checked every 10 minutes). A second HA cannot be seen this way; while live,
the second-controller check catches it, and in shadow mode the blocker of #5.

B18: the serial number never goes into the message or the diagnostics, only the set number and
the integration's domain.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN

if TYPE_CHECKING:
    from . import ZephyrRuntime
    from .coordinator import SetCoordinator

ISSUE_ID: Final = "set_elsewhere"
CHECK_EVERY: Final = timedelta(minutes=10)


def _matches(device: dr.DeviceEntry, serial: str) -> bool:
    """Does a device carry this serial number: as serial, in an identifier or in its name."""
    if (device.serial_number or "").lower() == serial:
        return True
    if any(serial in str(value).lower() for _, value in device.identifiers):
        return True
    return any(serial in (name or "").lower() for name in (device.name, device.name_by_user))


def _active(hass: HomeAssistant, device: dr.DeviceEntry) -> bool:
    """A device that is enabled and has an enabled integration (other than ZEPHYR)."""
    if device.disabled_by is not None:
        return False
    for entry_id in device.config_entries:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None and entry.domain != DOMAIN and entry.disabled_by is None:
            return True
    return False


def _integration(hass: HomeAssistant, device: dr.DeviceEntry) -> str:
    for entry_id in device.config_entries:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None and entry.domain != DOMAIN:
            return entry.domain
    return next((domain for domain, _ in device.identifiers if domain != DOMAIN), "?")


def sets_elsewhere(hass: HomeAssistant, coordinators: Mapping[str, SetCoordinator]) -> list[dict[str, Any]]:
    """Every set of ZEPHYR that also shows up as a device of another integration."""
    devices = [
        d for d in dr.async_get(hass).devices.values() if not any(domain == DOMAIN for domain, _ in d.identifiers) and _active(hass, d)
    ]
    found: list[dict[str, Any]] = []
    for coordinator in coordinators.values():
        serial = coordinator.serial.strip().lower()
        if len(serial) < 6:
            continue  # too short to match safely
        for device in devices:
            if _matches(device, serial):
                found.append({"set": coordinator.number, "integration": _integration(hass, device)})
    return sorted(found, key=lambda f: (f["set"], f["integration"]))


class Elsewhere:
    """Looks every 10 minutes; a repair only while ZEPHYR is live."""

    def __init__(self, hass: HomeAssistant, runtime: ZephyrRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self.found: list[dict[str, Any]] = []

    @callback
    def check(self, *_: Any) -> None:
        self.found = sets_elsewhere(self.hass, self.runtime.coordinators)
        control = self.runtime.control
        live = control is not None and not control.shadow
        if not self.found or not live:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_ID)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_ID,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_ID,
            translation_placeholders={
                "sets": ", ".join(str(n) for n in sorted({f["set"] for f in self.found})),
                "integrations": ", ".join(sorted({f["integration"] for f in self.found})),
            },
        )

    @callback
    def async_start(self) -> Callable[[], None]:
        self.check()
        stop = async_track_time_interval(self.hass, self.check, CHECK_EVERY)
        # A device added or removed: look again right away, so the panel is up to date.
        stop_registry = self.hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, self.check)

        def unload() -> None:
            stop()
            stop_registry()
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_ID)

        return unload
