"""Flexible loads in Home Assistant (SPEC-zephyr-control Z2): ``zephyr.plan_flexible``.

Another integration (ZEPHYR Control) or an automation asks for an amount of energy before a
deadline (an EV charger, a heat-pump buffer, a boiler). The requests are kept in a store, the
planner places them in each plan (``core.flexible``), and the result is in the plan
(``zephyr.get_plan`` → ``flexible``) and in the answer of the action.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, LOGGER
from .core.flexible import FlexPlan, FlexRequest, expired

STORAGE_VERSION: Final = 1
EVENT_PLAN_CHANGED: Final = "zephyr_plan_changed"
"""SPEC-zephyr-control Z3: the blocks of a flexible load moved (or it was cleared)."""


class FlexibleManager:
    """The requests for flexible loads and their latest placement."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self.hass = hass
        self.requests: dict[str, FlexRequest] = {}
        self.plans: dict[str, FlexPlan] = {}
        self.planned_at: datetime | None = None
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.flexible")
        self._replan: Callable[[], None] = lambda: None
        self._listeners: list[Callable[[], None]] = []
        self._new_load: list[Callable[[str], None]] = []
        self._fired: dict[str, tuple[Any, ...]] = {}
        """Per load what the last event said (blocks, reachable), so only a change fires one."""

    async def async_start(self, replan: Callable[[], None]) -> Callable[[], None]:
        self._replan = replan
        stored = await self._store.async_load() or {}
        for raw in stored.get("requests") or []:
            try:
                req = FlexRequest.from_dict(raw)
            except (KeyError, TypeError, ValueError):
                continue
            if not expired(req, dt_util.utcnow()):
                self.requests[req.load] = req
        # Each quarter the entities say what runs now (the plan itself changes less often).
        return async_track_time_change(self.hass, self._on_quarter, minute=[0, 15, 30, 45], second=1)

    @callback
    def _on_quarter(self, _now: datetime) -> None:
        self._notify()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def async_on_new_load(self, listener: Callable[[str], None]) -> Callable[[], None]:
        """For the platforms: a load that was not there yet gets its entities."""
        self._new_load.append(listener)
        return lambda: self._new_load.remove(listener)

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    def power_now(self, load: str, now: datetime | None = None) -> float:
        """W the plan has for ``load`` in this quarter (0: not now, or no plan)."""
        plan = self.plans.get(load)
        return plan.power_at(now or dt_util.utcnow()) if plan is not None else 0.0

    def _fire(self, load: str, data: dict[str, Any]) -> None:
        key = (
            tuple((b["start"], b["end"], b["power_w"]) for b in data.get("blocks", [])),
            data.get("reachable"),
            data.get("cleared", False),
        )
        if self._fired.get(load) == key:
            return
        self._fired[load] = key
        self.hass.bus.async_fire(EVENT_PLAN_CHANGED, {"load": load, **data})

    def _save(self) -> None:
        # At once (a request is rare): a reload right after it must still find it.
        data = {"requests": [r.as_dict() for r in self.requests.values()]}
        self.hass.async_create_task(self._store.async_save(data), "zephyr: save flexible loads")

    def request(self, req: FlexRequest) -> None:
        """A new or changed request (one per load): the planner places it in the next plan."""
        new = req.load not in self.requests
        self.requests[req.load] = req
        if new:
            for listener in list(self._new_load):
                listener(req.load)
        self._save()
        LOGGER.info("Flexible load %s: %.2f kWh before %s", req.load, req.energy_kwh, dt_util.as_local(req.deadline).strftime("%a %H:%M"))
        self._replan()

    def clear(self, load: str) -> bool:
        found = self.requests.pop(load, None) is not None
        self.plans.pop(load, None)
        if found:
            self._save()
            self._fire(load, {"blocks": [], "kwh": 0.0, "need_kwh": 0.0, "cost": 0.0, "reachable": False, "cleared": True})
            self._notify()
            self._replan()
        return found

    def active(self, now: datetime) -> list[FlexRequest]:
        """The requests still ahead; the expired ones are dropped."""
        gone = [k for k, r in self.requests.items() if expired(r, now)]
        for key in gone:
            del self.requests[key]
            self.plans.pop(key, None)
            self._fire(key, {"blocks": [], "kwh": 0.0, "need_kwh": 0.0, "cost": 0.0, "reachable": False, "cleared": True})
        if gone:
            self._save()
        return list(self.requests.values())

    def published(self, plans: dict[str, FlexPlan], now: datetime) -> None:
        self.plans = plans
        self.planned_at = now
        for load, plan in plans.items():
            self._fire(load, plan.as_dict() | {"load": load})
        self._notify()

    def response(self) -> dict[str, Any]:
        """For ``zephyr.get_plan`` and the diagnostics."""
        return {
            "planned_at": self.planned_at.isoformat() if self.planned_at else None,
            "loads": {
                k: {**self.plans[k].as_dict(), "request": r.as_dict()} if k in self.plans else {"request": r.as_dict()}
                for k, r in self.requests.items()
            },
        }
