"""kWh today and power now from an energy counter (OPDRACHT-verbruikers-temperatuur, *Stroom*).

For a large consumer the battery may feed (a heat pump, ``not_from_battery`` off): it is no
excluded load, so nothing else follows its counter. Per counter the value at the start of the
day (the last value seen before midnight), the use since then, and a power from the last
increases. A counter that drops (reset, replaced) starts again from its new value.

Pure Python, no Home Assistant.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any

POWER_WINDOW_S = 600.0
"""Power now: the increase over the last ten minutes."""
POWER_STALE_S = 900.0
"""No reading for this long and the last power was > 0: unknown (a counter that only reports on change shows 0 W then)."""


@dataclass(slots=True)
class _Counter:
    day: str | None = None
    used: float = 0.0
    """kWh today up to ``last``."""
    last: float | None = None
    complete: bool = True
    """False when the day started without a reading from before midnight."""
    readings: deque[tuple[float, float]] = field(default_factory=lambda: deque(maxlen=200))


class CounterDay:
    def __init__(self) -> None:
        self._counters: dict[str, _Counter] = {}

    def observe(self, entity: str, kwh: float | None, now: float, day: str) -> None:
        c = self._counters.setdefault(entity, _Counter())
        if c.day != day:
            # A new day: the use so far belongs to yesterday. Without an earlier value the day is
            # counted from its first reading (incomplete).
            c.complete = c.last is not None
            c.day, c.used = day, 0.0
        if kwh is None:
            return
        if c.last is not None and kwh >= c.last:
            c.used += kwh - c.last
        c.last = kwh
        c.readings.append((now, kwh))
        while c.readings and now - c.readings[0][0] > POWER_WINDOW_S and len(c.readings) > 2:
            c.readings.popleft()

    def today(self, entity: str, day: str) -> float | None:
        c = self._counters.get(entity)
        if c is None or c.last is None:
            return None
        return c.used if c.day == day else 0.0

    def complete(self, entity: str, day: str) -> bool:
        c = self._counters.get(entity)
        return c is not None and c.day == day and c.complete

    def power(self, entity: str, now: float) -> float | None:
        """W from the increase over the last readings; 0 W when the counter stood still."""
        c = self._counters.get(entity)
        if c is None or len(c.readings) < 2:
            return None
        (t0, v0), (t1, v1) = c.readings[0], c.readings[-1]
        span = max(now, t1) - t0
        if span <= 0 or v1 < v0:
            return None
        watts = (v1 - v0) * 3_600_000 / span
        if now - t1 > POWER_STALE_S and watts > 0:
            return None
        return watts

    # --- store --------------------------------------------------------------------

    def as_dict(self) -> dict[str, Any]:
        return {e: {"day": c.day, "used": round(c.used, 4), "last": c.last, "complete": c.complete} for e, c in self._counters.items()}

    def restore(self, data: Any) -> None:
        if not isinstance(data, dict):
            return
        for entity, raw in data.items():
            if not isinstance(raw, dict):
                continue
            try:
                last = None if raw.get("last") is None else float(raw["last"])
                self._counters[str(entity)] = _Counter(
                    day=raw.get("day"), used=float(raw.get("used") or 0.0), last=last, complete=bool(raw.get("complete", True))
                )
            except (TypeError, ValueError):
                continue
