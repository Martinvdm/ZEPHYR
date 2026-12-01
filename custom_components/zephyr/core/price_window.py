"""Price slots from the Nord Pool sensor, for the planner and the cost log.

Until 0.8.151 this module also chose the most expensive hours and a reserve for
zero-meter control (PLAN-M4b §2.6). That is gone (Bjorn 1-12): zero-meter control
delivers what the battery has, whatever the prices; the planner weighs prices.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class PriceSlot:
    start: datetime
    end: datetime
    price: float
    """Bare market price (€/kWh); only the order matters."""

    @property
    def hours(self) -> float:
        return (self.end - self.start).total_seconds() / 3600


def _as_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


def parse_nordpool_raw(items: Iterable[Any] | None) -> list[PriceSlot]:
    """``raw_today`` / ``raw_tomorrow`` of the Nord Pool custom integration: ``{start, end, value}``."""
    slots: list[PriceSlot] = []
    for item in items or ():
        if not isinstance(item, Mapping):
            continue
        start, end, value = _as_datetime(item.get("start")), _as_datetime(item.get("end")), item.get("value")
        if start is None or end is None or end <= start or not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        slots.append(PriceSlot(start, end, float(value)))
    return sorted(slots, key=lambda s: s.start)
