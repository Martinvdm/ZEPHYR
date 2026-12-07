"""Consumers in view on the screen *Stroom*: the appliances with a plug (B36) and the airco (B41).

Per consumer: power now and kWh today (``core.devices.DayEnergy`` from the plug's power), and
where it sits in the house picture (floor). The floors are set in the panel
(*Instellingen → Huis in beeld*) and kept in a store with today's energy.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .core.aircos import AircoConfig, shared_with
from .core.counter_day import CounterDay
from .core.devices import FLOORS, DayEnergy
from .core.solar_now import watts

if TYPE_CHECKING:
    from . import ZephyrRuntime

STORAGE_VERSION = 1
AIRCO = "airco"
# Items of the house picture: each can get a box and a spot on an own picture.
# Built-in pictures: the default house (3 storeys), the alternative house (2 storeys), the old house;
# "schema" is no picture: sun, grid, battery and charger as cards around the house.
HOUSE_STYLES = ("default", "alt", "old", "schema")
PICTURE_ITEMS = ("roof", "shed_solar", "battery", "grid", "ev", "home", "attic", "first", "ground", "shed")
PICTURE_MAX_BYTES = 3_000_000
_MAGIC = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG", "image/png"))


def picture_mime(data: bytes) -> str | None:
    """The image type from its first bytes: JPEG, PNG or WebP, else None."""
    for magic, mime in _MAGIC:
        if data.startswith(magic):
            return mime
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _fraction(value: Any) -> float:
    return min(1.0, max(0.0, float(value)))


DEFAULT_FLOOR = {"washer": "attic", "dryer_heat_pump": "attic", "dryer_condenser": "attic", "dishwasher": "ground", AIRCO: "ground"}
ENERGY_UNITS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}


def kwh_of(state: State | None) -> float | None:
    """A counter's value in kWh (Wh, kWh, MWh), None when unknown."""
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    factor = ENERGY_UNITS.get(state.attributes.get("unit_of_measurement") or "kWh")
    try:
        return None if factor is None else float(state.state) * factor
    except ValueError:
        return None


class StroomDevices:
    """Power now and kWh today per consumer in view, and their floors."""

    def __init__(self, hass: HomeAssistant, entry_id: str, runtime: ZephyrRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self.energy = DayEnergy()
        self.counters = CounterDay()
        """kWh today of the large consumers the battery may feed (a heat pump)."""
        self.floors: dict[str, str] = {}
        self.hidden: set[str] = set()
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.house")
        # Own picture (Instellingen → Apparaten): the image itself in a file next to the store.
        self.picture_path = hass.config.path(".storage", f"{DOMAIN}.{entry_id}.house_picture")
        self.picture: dict[str, Any] = self._empty_picture()

    # --- which consumers --------------------------------------------------------------

    def plugs(self) -> list[tuple[str, str, str, str]]:
        """(id, name, kind, power entity) of the appliances with a plug."""
        manager = self.runtime.appliances
        if manager is None:
            return []
        return [(a.id, a.name, a.kind, a.power_entity) for a in manager.appliances.values() if a.power_entity]

    def ordinary(self) -> list[AircoConfig]:
        """Large consumers the battery may feed (``not_from_battery`` off): shown as ordinary consumers."""
        control = self.runtime.control
        if control is None:
            return []
        return [c for c in control.consumers if not c.not_from_battery]

    def has_airco(self) -> bool:
        control = self.runtime.control
        return control is not None and control.excluded is not None

    def floor_of(self, device_id: str, kind: str) -> str:
        return self.floors.get(device_id) or DEFAULT_FLOOR.get(kind, "ground")

    # --- start, store -----------------------------------------------------------------

    async def async_start(self) -> Callable[[], None]:
        stored = await self._store.async_load() or {}
        self.floors = {str(k): str(v) for k, v in (stored.get("floors") or {}).items() if v in FLOORS}
        self.hidden = {str(x) for x in stored.get("hidden") or []}
        self.energy.restore(stored.get("energy"), dt_util.now().date())
        self.counters.restore(stored.get("counters"))
        self.picture = self._clean_picture(stored.get("picture"))
        unsubs: list[Callable[[], None]] = []
        entities = [p[3] for p in self.plugs()]
        if entities:
            unsubs.append(async_track_state_change_event(self.hass, entities, self._on_plug))
            for device_id, _name, _kind, entity in self.plugs():
                self._observe(device_id, self.hass.states.get(entity))
        counters = [e for c in self.ordinary() for e in c.energy_entities]
        if counters:
            unsubs.append(async_track_state_change_event(self.hass, counters, self._on_counter))
            for entity in counters:
                self._count(entity, self.hass.states.get(entity))
        unsubs.append(async_track_time_interval(self.hass, self._save, timedelta(minutes=5)))

        def stop() -> None:
            for unsub in unsubs:
                unsub()
            self.hass.async_create_task(self._save(), "zephyr: save the house view")

        return stop

    async def _save(self, _now: Any = None) -> None:
        await self._store.async_save(
            {
                "floors": self.floors,
                "hidden": sorted(self.hidden),
                "energy": self.energy.as_dict(),
                "counters": self.counters.as_dict(),
                "picture": self.picture,
            }
        )

    # --- own picture --------------------------------------------------------------------

    @staticmethod
    def _empty_picture() -> dict[str, Any]:
        return {"custom": False, "style": "default", "version": 0, "mime": None, "width": 0, "height": 0, "items": {}, "hidden": []}

    def _clean_picture(self, raw: Any) -> dict[str, Any]:
        out = self._empty_picture()
        if not isinstance(raw, dict):
            return out
        out["version"] = int(raw.get("version") or 0)
        out["style"] = raw.get("style") if raw.get("style") in HOUSE_STYLES else "default"
        out["mime"] = raw.get("mime") if raw.get("mime") in ("image/jpeg", "image/png", "image/webp") else None
        out["width"], out["height"] = int(raw.get("width") or 0), int(raw.get("height") or 0)
        out["custom"] = bool(raw.get("custom")) and out["mime"] is not None
        out["items"] = self._clean_items(raw.get("items"))
        out["hidden"] = [x for x in raw.get("hidden") or [] if x in PICTURE_ITEMS]
        return out

    @staticmethod
    def _clean_items(raw: Any) -> dict[str, dict[str, list[float]]]:
        items: dict[str, dict[str, list[float]]] = {}
        for key, value in (raw or {}).items():
            if key not in PICTURE_ITEMS or not isinstance(value, dict):
                continue
            try:
                items[key] = {part: [_fraction(value[part][0]), _fraction(value[part][1])] for part in ("box", "point") if part in value}
            except (TypeError, ValueError, IndexError, KeyError):
                continue
        return items

    def picture_view(self) -> dict[str, Any]:
        """The own picture for the panel; ``has_image`` says whether one was uploaded."""
        p = self.picture
        return {
            "custom": p["custom"],
            "style": p["style"],
            "has_image": p["mime"] is not None,
            "version": p["version"],
            "width": p["width"],
            "height": p["height"],
            "items": p["items"],
            "hidden": p["hidden"],
        }

    async def async_set_picture_image(self, data: bytes, width: int, height: int) -> None:
        """Store an uploaded picture (already scaled down in the panel) and switch to it."""
        mime = picture_mime(data)
        if mime is None:
            raise ValueError("not_an_image")
        if len(data) > PICTURE_MAX_BYTES:
            raise ValueError("too_large")
        await self.hass.async_add_executor_job(self._write_picture, data)
        self.picture.update(custom=True, version=self.picture["version"] + 1, mime=mime, width=max(1, width), height=max(1, height))
        await self._save()

    def _write_picture(self, data: bytes) -> None:
        os.makedirs(os.path.dirname(self.picture_path), exist_ok=True)
        tmp = f"{self.picture_path}.tmp"
        with open(tmp, "wb") as handle:
            handle.write(data)
        os.replace(tmp, self.picture_path)

    async def async_set_picture(self, custom: bool, items: dict[str, Any], hidden: list[str], style: str | None = None) -> None:
        """Own picture on or off, which built-in house, and where each item's box and spot are (fractions of the picture)."""
        self.picture["custom"] = custom and self.picture["mime"] is not None
        if style in HOUSE_STYLES:
            self.picture["style"] = style
        self.picture["items"] = self._clean_items(items)
        self.picture["hidden"] = [x for x in hidden if x in PICTURE_ITEMS]
        await self._save()

    async def async_clear_picture(self) -> None:
        """Remove the own picture; the default house returns."""
        await self.hass.async_add_executor_job(self._remove_picture)
        self.picture = {**self._empty_picture(), "style": self.picture["style"], "version": self.picture["version"] + 1}
        await self._save()

    def _remove_picture(self) -> None:
        if os.path.exists(self.picture_path):
            os.remove(self.picture_path)

    async def async_read_picture(self) -> tuple[bytes, str] | None:
        """The stored picture and its type, or None."""
        mime = self.picture["mime"]
        if mime is None:
            return None

        def read() -> bytes | None:
            if not os.path.exists(self.picture_path):
                return None
            with open(self.picture_path, "rb") as handle:
                return handle.read()

        data = await self.hass.async_add_executor_job(read)
        return None if data is None else (data, mime)

    async def async_set_layout(self, floors: dict[str, str], hidden: list[str]) -> None:
        self.floors = {str(k): v for k, v in floors.items() if v in FLOORS}
        self.hidden = {str(x) for x in hidden}
        await self._save()

    @callback
    def _on_plug(self, event: Event[EventStateChangedData]) -> None:
        entity = event.data["entity_id"]
        for device_id, _name, _kind, power_entity in self.plugs():
            if power_entity == entity:
                self._observe(device_id, event.data["new_state"])

    @callback
    def _on_counter(self, event: Event[EventStateChangedData]) -> None:
        self._count(event.data["entity_id"], event.data["new_state"])

    def _count(self, entity: str, state: State | None) -> None:
        self.counters.observe(entity, kwh_of(state), time.time(), dt_util.now().date().isoformat())

    def _observe(self, device_id: str, state: State | None) -> None:
        now = dt_util.now()
        value = None
        if state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            value = watts(state.state, state.attributes.get("unit_of_measurement"))
        self.energy.observe(device_id, value, time.time(), now.date(), dt_util.start_of_local_day().timestamp())

    # --- view -------------------------------------------------------------------------

    def _power_entity(self, entity: str | None) -> float | None:
        """W from a consumer's own power meter (W or kW); a current meter is left to the counter."""
        if entity is None:
            return None
        state = self.hass.states.get(entity)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        if state.attributes.get("unit_of_measurement") not in ("W", "kW"):
            return None
        return watts(state.state, state.attributes.get("unit_of_measurement"))

    def _hvac(self, entity: str | None) -> dict[str, str | None] | None:
        """Mode and action of a climate entity; None without one or while unavailable."""
        state = self.hass.states.get(entity) if entity else None
        if state is None or state.state in ("unavailable", "unknown"):
            return None
        action = state.attributes.get("hvac_action")
        return {"mode": state.state, "action": str(action) if action else None}

    def view(
        self,
        aircos_today_kwh: dict[str, float] | None = None,
        aircos_excluded_kwh: dict[str, float] | None = None,
        complete: bool = True,
    ) -> list[dict[str, Any]]:
        """Consumers for the panel, plugs first, then the air conditioners.

        OPDRACHT-airco-gemeten-verbruik §3: per air conditioner the measured use (``power_w``,
        ``today_kwh``) and the part the battery may not feed (``excluded_w``, ``today_excluded_kwh``).
        A shared meter gives all its members the same values, with ``shared_with``. The kWh come
        from the cost log; ``None`` without it. ``today_complete`` is false when today has quarters
        from before the measured use was logged."""
        now = dt_util.now()
        epoch, midnight = time.time(), dt_util.start_of_local_day().timestamp()
        out: list[dict[str, Any]] = []
        for device_id, name, kind, _entity in self.plugs():
            power = self.energy.power(device_id, epoch)
            out.append(
                {
                    "id": device_id,
                    "name": name,
                    "kind": kind,
                    "floor": self.floor_of(device_id, kind),
                    "shown": device_id not in self.hidden,
                    "power_w": None if power is None else round(power),
                    "today_kwh": round(self.energy.today(device_id, epoch, now.date(), midnight), 3),
                }
            )
        day = now.date().isoformat()
        control = self.runtime.control
        # A shared meter over all large consumers: an air conditioner without blocked modes is an
        # ordinary consumer, but still shares its meter (OPDRACHT-airco-standen, shared meter).
        shared = shared_with(control.consumers) if control is not None else {}
        power_shared = control.power_shared_with() if control is not None else {}
        for consumer in self.ordinary():
            # OPDRACHT-verbruikers-temperatuur: a heat pump the battery may feed is an ordinary consumer.
            kwh = [self.counters.today(e, day) for e in consumer.energy_entities]
            powers = [self.counters.power(e, epoch) for e in consumer.energy_entities]
            power = self._power_entity(consumer.power_entity)
            if power is None and any(p is not None for p in powers):
                power = sum(p or 0.0 for p in powers)
            hvac = self._hvac(consumer.climate_entity) if consumer.kind == AIRCO else None
            if hvac is not None and hvac["mode"] == "off":
                power = 0.0  # off uses nothing; its meter may report the shared outdoor unit (6-12)
            out.append(
                {
                    "id": consumer.id,
                    "name": consumer.name or None,
                    "kind": consumer.kind,
                    "floor": self.floors.get(consumer.id) or consumer.floor or "ground",
                    "shown": consumer.id not in self.hidden,
                    "power_w": None if power is None else round(power),
                    "today_kwh": None if all(k is None for k in kwh) else round(sum(k or 0.0 for k in kwh), 3),
                    "today_complete": all(self.counters.complete(e, day) for e in consumer.energy_entities),
                    "from_battery": True,
                    "shared_with": shared.get(consumer.id, []),
                    # OPDRACHT-airco-buitenunit-stroom: also an ordinary consumer can share an outdoor unit.
                    "power_shared_with": power_shared.get(consumer.id, {}).get("with", []),
                    **({"hvac": hvac} if consumer.kind == AIRCO else {}),
                }
            )
        if control is not None and control.excluded is not None:
            now_m = time.monotonic()
            for airco in control.aircos:
                load = control.excluded.loads[airco.id]
                used = None if aircos_today_kwh is None else aircos_today_kwh.get(airco.id, 0.0)
                aside = None if aircos_excluded_kwh is None else aircos_excluded_kwh.get(airco.id, 0.0)
                out.append(
                    {
                        "id": airco.id,
                        "name": airco.name or None,
                        # Its own kind: a charge point (ev) is the picture's charge point and tile.
                        "kind": airco.kind,
                        "floor": self.floors.get(airco.id) or airco.floor or DEFAULT_FLOOR[AIRCO],
                        "shown": airco.id not in self.hidden,
                        "power_w": round(load.used_power(now_m)),
                        "excluded_w": round(load.power(now_m)),
                        "today_kwh": None if used is None else round(used, 3),
                        "today_excluded_kwh": None if aside is None else round(aside, 3),
                        "today_complete": complete,
                        "blocked_modes": sorted(load.blocked_modes),
                        # A shared meter (multi-split): power and kWh are of the whole meter, once.
                        "shared_with": shared.get(airco.id, []),
                        # OPDRACHT-airco-buitenunit-stroom: own counter (kWh per unit), but the power
                        # is that of the outdoor unit: the panel splits the power only.
                        "power_shared_with": power_shared.get(airco.id, {}).get("with", []),
                        # Per indoor unit its own climate state: a shared meter cannot tell them apart.
                        "hvac": self._hvac(airco.climate_entity),
                    }
                )
        return out


def known_today_kwh(devices: list[dict[str, Any]]) -> float:
    """kWh of the measured consumers today, a shared meter once (for *Overig huis*)."""
    total, seen = 0.0, set()
    for device in devices:
        group = frozenset([device["id"], *device.get("shared_with", [])])
        if group in seen:
            continue
        seen.add(group)
        total += device.get("today_kwh") or 0.0
    return total
