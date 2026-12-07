"""The solar production counters (kWh), summed (OPDRACHT-zonteller-meerdere).

Users with more than one inverter (or an inverter plus micro-inverters) choose several counters.
ZEPHYR uses their total. When one of them is not readable the total is ``None``: a partial sum
would drop for a moment and jump back, which disturbs the power estimate and the hourly reading.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import CONF_SOLAR_ENERGY, DOMAIN
from .core.solar_history import energy_kwh


def solar_counter_entities(options: Mapping[str, Any]) -> list[str]:
    """The chosen counters as a list (also an old single string)."""
    value = options.get(CONF_SOLAR_ENERGY)
    if isinstance(value, str):
        return [value] if value else []
    return [str(v) for v in value or [] if v]


def own_skipped(hass: HomeAssistant, entities: Iterable[str]) -> list[str]:
    """Without ZEPHYR's own sensors: the sets' solar is already counted from the sets."""
    registry = er.async_get(hass)
    return [e for e in entities if (entry := registry.async_get(e)) is None or entry.platform != DOMAIN]


def reading_kwh(hass: HomeAssistant, entity_id: str) -> float | None:
    """One counter in kWh; None when unavailable, unknown, not a number or in an unknown unit."""
    state = hass.states.get(entity_id)
    if state is None:
        return None
    try:
        value = float(state.state)
    except ValueError:
        return None
    return energy_kwh(value, state.attributes.get("unit_of_measurement"))


def solar_counter_total(hass: HomeAssistant, entities: Iterable[str]) -> float | None:
    """The sum of the counters in kWh; None when there are none or one is not readable."""
    ids = own_skipped(hass, entities)
    if not ids:
        return None
    total = 0.0
    for entity_id in ids:
        kwh = reading_kwh(hass, entity_id)
        if kwh is None:
            return None
        total += kwh
    return total


DAILY_WORDS = ("today", "daily", "vandaag", "dag", "day", "heute", "tages", "jour", "aujourd")
"""Words in an entity id or name that tell a counter of today (``OPDRACHT-zonteller-dagreset`` §2)."""


def looks_daily(hass: HomeAssistant, entity: str) -> bool:
    """A counter that starts at 0 every day: ``last_reset``, ``state_class: total``, or a word of
    the day in its id or name. Allowed, but a lifetime counter is more reliable: the panel says so."""
    state = hass.states.get(entity)
    attrs = state.attributes if state is not None else {}
    if attrs.get("last_reset") or attrs.get("state_class") == "total":
        return True
    text = f"{entity.split('.', 1)[-1]} {attrs.get('friendly_name') or ''}".lower().replace("-", "_").replace(" ", "_")
    words = set(text.split("_"))
    return any(word in words for word in DAILY_WORDS)


def counters_view(hass: HomeAssistant, entities: Iterable[str]) -> dict[str, Any]:
    """For the diagnostics: how many counters and per counter whether it is readable (no values)."""
    ids = list(entities)
    own = set(ids) - set(own_skipped(hass, ids))
    return {
        "count": len(ids),
        "valid": [reading_kwh(hass, e) is not None and e not in own for e in ids],
        "own_skipped": len(own),
        "daily": [looks_daily(hass, e) for e in ids],
    }
