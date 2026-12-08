"""Curtail surplus solar at a negative export price (PLANNING 1.1/1.2, OPDRACHT-afknijpen-meerdere-omvormers).

Every quarter the export price of that quarter (market price with the tariffs, as in the cost
log) decides: below zero, surplus solar should not be exported. With mode *ZEPHYR* this blocks
export of the sets' own PV (``gridReverse``, via the engine) and drives the inverters in the
list (``curtail_inverters``, ``core.curtail_inverters``): the largest with a limit regulates on
the grid meter every 10 s; when it is at 0 % and the house still exports, the smallest are
switched off (only with ``curtail_switch_off``); an export-limit switch is on while negative.

One captain (scan #2): in shadow mode nothing goes to an inverter unless the user asked for it
(``curtail_in_shadow``). Outside a negative price ZEPHYR only undoes its own limits and switches
and then lets go, so another system can drive the inverters. Once after a start ZEPHYR syncs the
regulator to its wish, since its own limit of before the restart is not known.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import SERVICE_TURN_OFF, SERVICE_TURN_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_change
from homeassistant.helpers.sun import is_up
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CURTAIL_IN_SHADOW,
    CONF_CURTAIL_INVERTERS,
    CONF_CURTAIL_MODE,
    CONF_CURTAIL_SWITCH_OFF,
    CONF_PRICE_ENTITY,
    CURTAIL_EXTERNAL,
    CURTAIL_OFF,
    CURTAIL_ZEPHYR,
    LOGGER,
)
from .core.curtail_inverters import (
    EXPORT_LIMIT,
    LIMIT,
    SWITCH,
    Inverter,
    Shedder,
    inverters_from_options,
    regulator_percent,
    roles,
)
from .core.curtail_limit import should_write
from .prices import price_state

if TYPE_CHECKING:
    from . import ZephyrRuntime


def planner_curtails(options: Mapping[str, Any]) -> bool:
    """Does the planner count surplus at a negative price as curtailed?"""
    mode = options.get(CONF_CURTAIL_MODE, CURTAIL_OFF)
    inverter = any(i.kind != LIMIT or i.rated_w for i in inverters_from_options(options, CONF_CURTAIL_INVERTERS))
    return mode == CURTAIL_EXTERNAL or (mode == CURTAIL_ZEPHYR and inverter)


class CurtailManager:
    """Decides per quarter whether export is blocked, and drives the inverters."""

    def __init__(self, hass: HomeAssistant, options: Mapping[str, Any], runtime: ZephyrRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self.mode: str = options.get(CONF_CURTAIL_MODE, CURTAIL_OFF)
        self.price_entity: str | None = options.get(CONF_PRICE_ENTITY)
        self.negative = False
        self.sell: float | None = None
        self.checked_at: str | None = None
        self.inverters: list[Inverter] = inverters_from_options(options, CONF_CURTAIL_INVERTERS)
        self.regulator, self.units, self.export_limits = roles(self.inverters)
        self.switch_off = bool(options.get(CONF_CURTAIL_SWITCH_OFF, False))
        """The user allows switching inverters off (OPDRACHT: one knob, however many there are)."""
        self.in_shadow = bool(options.get(CONF_CURTAIL_IN_SHADOW, False))
        self.shedder = Shedder()
        self.written: dict[str, Any] = {}
        """Per inverter id: what ZEPHYR wrote last (a % or on/off); absent = let go."""
        self.wanted: dict[str, Any] = {}
        """Per inverter id: what ZEPHYR would set now, also when it may not write."""
        self.written_at: dict[str, str] = {}
        self._synced = False
        self._units_synced = False
        self.last_error: str | None = None

    # The panel and the tests of before: the regulator's limit.
    @property
    def limit_written(self) -> int | None:
        value = self.written.get(self.regulator.id) if self.regulator is not None else None
        return value if isinstance(value, int) and value < 100 else None

    @property
    def may_write(self) -> bool:
        """May ZEPHYR drive the inverters now: live, or in shadow mode when asked for."""
        if self.mode != CURTAIL_ZEPHYR:
            return False
        control = self.runtime.control
        return self.in_shadow or (control is not None and not control.shadow)

    @property
    def export_blocked(self) -> bool | None:
        """For the engine: block / allow ``gridReverse``; None = ZEPHYR leaves it alone."""
        return self.negative if self.mode == CURTAIL_ZEPHYR else None

    async def async_start(self) -> Callable[[], None]:
        unsub = async_track_time_change(self.hass, self._on_quarter, minute=[0, 15, 30, 45], second=5)
        cancel = async_call_later(self.hass, 10, self._on_quarter)
        unsub_limit = async_track_time_change(self.hass, self._on_limit_tick, second=list(range(0, 60, 10)))

        def stop() -> None:
            unsub()
            cancel()
            unsub_limit()

        return stop

    @callback
    def _on_quarter(self, _now: datetime | None = None) -> None:
        self.hass.async_create_task(self.async_check(), "zephyr: curtail check")

    def sell_now(self, now: datetime | None = None) -> float | None:
        """Export price of the current quarter (€/kWh), as the cost log applies it."""
        from .cost_recorder import market_price, quarter_floor

        now = now or dt_util.utcnow()
        start = quarter_floor(now)
        if not self.price_entity or self.runtime.tariffs is None:
            return None
        market = market_price(price_state(self.hass, self.price_entity), start)
        if market is None:
            return None
        from .core.tariff_table import billed_market

        tariffs = self.runtime.tariffs.tariffs_for(dt_util.as_local(start).date())
        state = price_state(self.hass, self.price_entity)
        billed = billed_market(start, market, tariffs.resolution_minutes, lambda t: market_price(state, t))
        sell, _ = tariffs.sell(billed, start, is_up(self.hass, start + timedelta(minutes=7, seconds=30)))
        return sell

    async def async_check(self) -> None:
        self.sell = self.sell_now()
        negative = self.sell is not None and self.sell < 0
        if negative != self.negative:
            LOGGER.info("Export price %s: export of surplus solar %s", self.sell, "blocked" if negative else "allowed")
        self.negative = negative
        self.checked_at = dt_util.utcnow().isoformat(timespec="seconds")
        if self.mode == CURTAIL_ZEPHYR and self.inverters:
            if not negative and not self._units_synced and self.may_write:
                await self._sync_after_start()
            for inverter in self.export_limits:
                await self._switch(inverter, on=negative)
            await self.async_limit()

    async def _sync_after_start(self) -> None:
        """Once after a start outside a negative price: what ZEPHYR may have left curtailed before
        the restart (its own states are not kept) goes back: export limits off, limits to 100 %.
        The regulator is synced in ``_regulate``, as before."""
        self._units_synced = True
        for inverter in self.inverters:
            if inverter is self.regulator:
                continue
            state = self.hass.states.get(inverter.entity)
            if state is None:
                continue
            if inverter.kind == LIMIT:
                current = self._number(inverter.entity)
                if current is not None and current < 100:
                    self.written[inverter.id] = int(current)  # treat as own, so it may be undone
                    await self._write_number(inverter, 100, own_undo=True)
            elif inverter.kind == EXPORT_LIMIT and state.state == "on":
                self.written[inverter.id] = True  # its curtailing state: undo it
                await self._switch(inverter, on=False)
            # An inverter switched off is left alone: the user may have turned it off himself.

    @callback
    def _on_limit_tick(self, _now: datetime) -> None:
        if self.mode == CURTAIL_ZEPHYR and (self.regulator is not None or self.units):
            self.hass.async_create_task(self.async_limit(), "zephyr: inverter limit")

    def _number(self, entity: str) -> float | None:
        state = self.hass.states.get(entity)
        try:
            return None if state is None else float(state.state)
        except ValueError:
            return None

    def _estimates(self, solar: float | None) -> dict[str, float]:
        """W each unit gives now: its share of the solar power by rated power (no own meter needed)."""
        on = [i for i in self.inverters if i.kind in (LIMIT, SWITCH) and i.id not in self.shedder.off]
        total = sum(i.rated_w or 0.0 for i in on)
        if solar is None or total <= 0:
            return {}
        return {i.id: solar * (i.rated_w or 0.0) / total for i in on if i.rated_w}

    async def async_limit(self) -> None:
        """Keep the inverters at what the house and the batteries take while the price is negative."""
        control = self.runtime.control
        solar, _ = control.external_solar() if control is not None else (None, False)
        grid = control.engine.p1_now if control is not None else None
        regulator = self.regulator
        current = self._number(regulator.entity) if regulator is not None else None
        # 1. The regulator: finely on the grid meter.
        if regulator is not None and regulator.rated_w:
            await self._regulate(regulator, current, solar, grid)
        # 2. The units: off one by one when the regulator cannot take more (OPDRACHT §2).
        percent = self.wanted.get(regulator.id) if regulator is not None else None
        changes = self.shedder.step(
            time.monotonic(),
            self.negative,
            grid,
            self.units,
            self.switch_off and self.may_write,  # in shadow mode nothing is switched, so nothing is off
            percent if isinstance(percent, (int, float)) else current,
            regulator is not None,
            self._estimates(solar),
        )
        by_id = {i.id: i for i in self.units}
        for unit_id, on in changes:
            unit = by_id.get(unit_id)
            if unit is None:
                continue
            self.wanted[unit.id] = on
            if unit.kind == SWITCH:
                await self._switch(unit, on=on)
            else:
                await self._write_number(unit, 100 if on else 0, own_undo=on)

    async def _regulate(self, regulator: Inverter, current: float | None, solar: float | None, grid: float | None) -> None:
        rated = float(regulator.rated_w or 0.0)
        if self.negative:
            if grid is None:
                return
            # What it gives now: at its own limit when limited, else its share of the solar.
            share = self._estimates(solar).get(regulator.id)
            limited = current is not None and current < 100
            own = rated * current / 100 if limited and current is not None else share
            if own is None:
                own = rated * (current if current is not None else 100) / 100
            if solar is not None:
                own = min(own, solar)
            # Leave room for the batteries to charge from the surplus first (the controller
            # takes it as soon as it sees export).
            wanted = regulator_percent(own, grid, self._charge_room(), rated)
            self.wanted[regulator.id] = wanted
            if not self.may_write:
                return
        else:
            self.wanted.pop(regulator.id, None)
            # Back to 100 % only to undo the own limit (also in shadow mode), or once after a start.
            own_limit = isinstance(self.written.get(regulator.id), int) and self.written[regulator.id] < 100
            if not own_limit and (self._synced or not self.may_write):
                return
            wanted = 100
        self._synced = True
        if not should_write(current, wanted):
            if wanted == 100:
                self.written.pop(regulator.id, None)
            return
        await self._write_number(regulator, wanted, own_undo=wanted == 100)

    async def _write_number(self, inverter: Inverter, value: int, own_undo: bool) -> None:
        if not self.may_write and not (own_undo and inverter.id in self.written):
            return
        try:
            await self.hass.services.async_call("number", "set_value", {"entity_id": inverter.entity, "value": value}, blocking=True)
        except Exception as err:
            self.last_error = f"{inverter.id}: {type(err).__name__}: {err}"
            LOGGER.warning("Curtail number %s: %s", inverter.entity, err)
            return
        if value >= 100:
            self.written.pop(inverter.id, None)
        else:
            self.written[inverter.id] = value
        self.written_at[inverter.id] = dt_util.utcnow().isoformat(timespec="seconds")
        self.last_error = None

    def _charge_room(self) -> float:
        """W the online sets could still charge on top of what they charge now (not when full)."""
        control = self.runtime.control
        max_soc = control.engine.settings.max_soc if control is not None else 100.0
        room = 0.0
        for coordinator in self.runtime.coordinators.values():
            data = coordinator.data
            report = data.report if data is not None else None
            if report is None or not coordinator.health.online or report.soc >= max_soc - 1:
                continue
            room += max(float(report.charge_max_limit or 2400) - max(report.charge_power_ac, 0.0), 0.0)
        return room

    async def _switch(self, inverter: Inverter, on: bool) -> None:
        """Turn a switch to ZEPHYR's wish; when the wish is to let go, only undo the own state.

        ``on``: the switch state itself. ZEPHYR's own (curtailing) state is *on* for an export-limit
        switch and *off* for an inverter switch."""
        if inverter.kind == EXPORT_LIMIT:
            self.wanted[inverter.id] = on
        curtailing = on if inverter.kind == EXPORT_LIMIT else not on
        own_now = inverter.id in self.written
        if curtailing == own_now:
            return  # already ours, or nothing of ours to undo (let go)
        if curtailing and not self.may_write:
            return
        state = self.hass.states.get(inverter.entity)
        current = None if state is None else state.state == "on"
        if current is not on:
            try:
                await self.hass.services.async_call(
                    "switch", SERVICE_TURN_ON if on else SERVICE_TURN_OFF, {"entity_id": inverter.entity}, blocking=True
                )
            except Exception as err:
                self.last_error = f"{inverter.id}: {type(err).__name__}: {err}"
                LOGGER.warning("Curtail switch %s: %s", inverter.entity, err)
                return
            self.written_at[inverter.id] = dt_util.utcnow().isoformat(timespec="seconds")
            self.last_error = None
        if curtailing:
            self.written[inverter.id] = on
        else:
            self.written.pop(inverter.id, None)

    def view(self) -> dict[str, Any]:
        """For the panel (SPEC-ui-planner §4.3): is ZEPHYR curtailing now, and how, per inverter."""
        active = self.mode == CURTAIL_ZEPHYR and self.negative
        regulator = self.regulator
        export_switch = self.export_limits[0] if self.export_limits else None
        return {
            "mode": self.mode,
            "negative": self.negative,
            "active": active,
            "percent": self.limit_written if active and regulator is not None else None,
            "switch_on": (self.written.get(export_switch.id) is True) if active and export_switch is not None else None,
            "export_blocked": bool(self.export_blocked),
            "writing": self.may_write,
            "wanted": self.wanted.get(regulator.id) if active and regulator is not None else None,
            # OPDRACHT-afknijpen-meerdere-omvormers §5: per inverter what is curtailed and how far.
            "inverters": [self._inverter_view(i, active) for i in self.inverters],
        }

    def _inverter_view(self, inverter: Inverter, active: bool) -> dict[str, Any]:
        role = "regulator" if inverter is self.regulator else "export_limit" if inverter.kind == EXPORT_LIMIT else "unit"
        written = self.written.get(inverter.id)
        if inverter.kind == LIMIT:
            percent = written if isinstance(written, int) else (100 if active else None)
            curtailed = isinstance(written, int) and written < 100
        else:
            percent = None
            curtailed = inverter.id in self.written
        return {
            "id": inverter.id,
            "name": inverter.name or None,
            "kind": inverter.kind,
            "role": role,
            "rated_w": inverter.rated_w,
            "curtailed": bool(curtailed),
            "percent": percent,
            "off": inverter.id in self.shedder.off,
        }

    def diagnostics(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "inverters": [
                {
                    **i.as_dict(),
                    "entity": None,  # B18: no entity names in the diagnostics
                    "role": self._inverter_view(i, self.negative)["role"],
                    "wanted": self.wanted.get(i.id),
                    "written": self.written.get(i.id),
                    "written_at": self.written_at.get(i.id),
                    "state": None if (st := self.hass.states.get(i.entity)) is None else st.state,
                }
                for i in self.inverters
            ],
            "switch_off": self.switch_off,
            "off": list(self.shedder.off),
            "limit_written": self.limit_written,
            "in_shadow": self.in_shadow,
            "may_write": self.may_write,
            "sell_now": self.sell,
            "negative": self.negative,
            "export_blocked": self.export_blocked,
            "checked_at": self.checked_at,
            "last_error": self.last_error,
        }
