"""Loads of ZEPHYR Control in Home Assistant (SPEC-zephyr-control Z5).

``zephyr.register_load`` / ``unregister_load`` put a device Control drives in the list of large
consumers (``core.control_loads``); a change reloads ZEPHYR once, like saving the list in the
panel. The event ``zephyr_control_state`` says what such a load does now and who switched it; the
last one per load is in ``zephyr.get_plan`` → ``control``, in the diagnostics and on the entities
of a flexible load.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .const import CONF_EXCLUDED_AIRCOS, CONF_EXCLUDED_CLIMATE, CONF_EXCLUDED_ENERGY, DOMAIN, LOGGER
from .core.control_loads import ControlStates, LoadError, LoadRegistration, Registered, register, unregister

EVENT_CONTROL_STATE: Final = "zephyr_control_state"


def _apply(hass: HomeAssistant, entry: Any, result: Registered) -> None:
    if not result.changed:
        return
    options = dict(entry.options)
    options[CONF_EXCLUDED_AIRCOS] = result.items
    for key, value in ((CONF_EXCLUDED_ENERGY, result.first_energy), (CONF_EXCLUDED_CLIMATE, result.first_climate)):
        if value:
            options[key] = value
        else:
            options.pop(key, None)
    hass.config_entries.async_update_entry(entry, options=options)
    hass.config_entries.async_schedule_reload(entry.entry_id)


def register_load(hass: HomeAssistant, entry: Any, req: LoadRegistration) -> dict[str, Any]:
    for key in ("energy_entity", "power_entity"):
        entity = getattr(req, key)
        if entity and hass.states.get(entity) is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entity_not_found", translation_placeholders={"entity": entity}
            )
    try:
        result = register(
            entry.options.get(CONF_EXCLUDED_AIRCOS),
            entry.options.get(CONF_EXCLUDED_ENERGY),
            entry.options.get(CONF_EXCLUDED_CLIMATE),
            req,
        )
    except LoadError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key=str(err), translation_placeholders={"load": req.load}
        ) from err
    _apply(hass, entry, result)
    if result.changed:
        LOGGER.info("Load %s registered by ZEPHYR Control (%s)", result.load, req.kind)
    return {"load": result.load, "known": result.known, "changed": result.changed, "reload": result.changed}


def unregister_load(hass: HomeAssistant, entry: Any, load: str) -> dict[str, Any]:
    result = unregister(
        entry.options.get(CONF_EXCLUDED_AIRCOS),
        entry.options.get(CONF_EXCLUDED_ENERGY),
        entry.options.get(CONF_EXCLUDED_CLIMATE),
        load,
    )
    _apply(hass, entry, result)
    if result.changed:
        LOGGER.info("Load %s removed by ZEPHYR Control", load)
    return {"load": load, "changed": result.changed, "reload": result.changed}


class ControlStateListener:
    """Keeps the last ``zephyr_control_state`` per load."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.states = ControlStates()
        self._listeners: list[Callable[[], None]] = []

    def async_start(self) -> Callable[[], None]:
        return self.hass.bus.async_listen(EVENT_CONTROL_STATE, self._on_event)

    @callback
    def _on_event(self, event: Event[Any]) -> None:
        load = self.states.report(event.data, dt_util.utcnow())
        if load is None:
            LOGGER.debug("zephyr_control_state ignored: %s", {k: event.data.get(k) for k in ("load", "state", "by")})
            return
        for listener in list(self._listeners):
            listener()

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def view(self) -> dict[str, Any]:
        return self.states.view()
