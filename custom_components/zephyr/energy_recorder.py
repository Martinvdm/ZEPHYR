"""Own energy counters per set in Home Assistant (SPEC-tellers, T1 and T2).

Listens to every read of every set, feeds ``core.energy_counters`` and keeps the counter
states in a store (``zephyr.<entry>.counters``), saved at most every 5 minutes and on unload.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import is_up
from homeassistant.util import dt as dt_util

from .const import DOMAIN, LOGGER
from .core.device_table import pack_info
from .core.energy_counters import EnergyCounters
from .core.models import SetReport

if TYPE_CHECKING:
    from . import ZephyrRuntime
    from .coordinator import SetCoordinator

STORAGE_VERSION = 1
SAVE_EVERY = timedelta(minutes=5)


def capacities(report: SetReport) -> dict[str, float]:
    """Capacity per pack (kWh) by serial number, for the packs ZEPHYR knows."""
    out: dict[str, float] = {}
    for pack in report.packs:
        info = pack_info(report.product, pack.pack_type, pack.serial)
        if info is not None:
            out[pack.serial] = info.capacity_kwh
    return out


class EnergyRecorder:
    """The counters of all sets of one ZEPHYR entry."""

    def __init__(self, hass: HomeAssistant, entry_id: str, runtime: ZephyrRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self.counters = EnergyCounters()
        self.counters.day_of = lambda epoch: dt_util.as_local(datetime.fromtimestamp(epoch, UTC)).date().isoformat()
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.counters")
        self._seen: dict[str, float | None] = {}
        self._gaps: list[dict[str, Any]] = []
        """Filled gaps not yet taken by the cost log (T3)."""
        self._listeners: list[Callable[[], None]] = []

    async def async_start(self) -> Callable[[], None]:
        self.counters.restore(await self._store.async_load())
        unsubs: list[Callable[[], None]] = []
        for coordinator in self.runtime.coordinators.values():
            unsubs.append(coordinator.async_add_listener(self._updated(coordinator)))
        unsubs.append(async_track_time_interval(self.hass, self._on_interval, SAVE_EVERY))

        def stop() -> None:
            for unsub in unsubs:
                unsub()
            self.hass.async_create_task(self._store.async_save(self.counters.as_dict()))

        return stop

    @callback
    def _on_interval(self, _now: datetime) -> None:
        # A plain lambda here ran in a worker thread (not a callback, not a coroutine) and
        # scheduled the store's timer from there: the loop's timer heap broke now and then.
        self._save()

    def _save(self) -> None:
        self._store.async_delay_save(self.counters.as_dict, 1)

    def _updated(self, coordinator: SetCoordinator) -> Callable[[], None]:
        @callback
        def handle() -> None:
            self.observe(coordinator)

        return handle

    def observe(self, coordinator: SetCoordinator) -> None:
        """One read of a set finished: a new ``last_success`` means a good report."""
        data = coordinator.data
        report = data.report if data is not None else None
        last = coordinator.health.last_success
        good = report is not None and last is not None and last != self._seen.get(coordinator.serial)
        self._seen[coordinator.serial] = last
        gap = self.counters.observe(
            coordinator.serial,
            report if good else None,
            dt_util.utcnow().timestamp(),
            good=good,
            capacities=capacities(report) if good and report is not None else None,
            daylight=self._daylight,
        )
        if gap is not None:
            LOGGER.debug("Set %s: gap of %s s filled (%s): %s", coordinator.number, gap["seconds"], gap["method"], gap["kwh"])
            if gap["kwh"]:
                self._gaps.append(gap)
                self._gaps = self._gaps[-50:]
            self._save()
        for listener in list(self._listeners):
            listener()

    def _daylight(self, start: float, end: float) -> bool:
        """Sun above the horizon in the middle of a gap."""
        return is_up(self.hass, datetime.fromtimestamp((start + end) / 2, UTC))

    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)

        def remove() -> None:
            self._listeners.remove(listener)

        return remove

    def take_gaps(self) -> list[dict[str, Any]]:
        """The gaps filled since the last call, for the cost log to spread over its quarters."""
        gaps, self._gaps = self._gaps, []
        return gaps

    def set_kwh(self, serial: str, key: str) -> float | None:
        counter = self.counters.sets.get(serial)
        return None if counter is None else counter.kwh[key]

    def diagnostics(self) -> dict[str, Any]:
        out = self.counters.diagnostics()
        numbers = {c.serial: c.number for c in self.runtime.coordinators.values()}
        for item, serial in zip(out["sets"], self.counters.sets, strict=False):
            item["set"] = numbers.get(serial)
        return out
