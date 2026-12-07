"""Fields whose meaning is not known yet, watched per set (BEVINDING-firmware-210, 7-12).

Firmware 2.0.5 and later (API version 4) report fields that Zendure does not describe:
``chargeAvailPower``, ``dischargeAvailPower``, ``derateFlag``, ``acReverse``, ``offGridSurplus``
and ``reset``. ``gridReverse`` got the value 0, and ``smartMode`` is reported to behave
differently. ZEPHYR does not act on them; it keeps, per set, every change with what the set did
at that moment, and how long each value held, so a diagnosis can show what they might mean.
A field the set does not report is not watched (no change from "missing").
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from typing import Any, Final

WATCHED: Final = (
    "chargeAvailPower",
    "dischargeAvailPower",
    "derateFlag",
    "acReverse",
    "offGridSurplus",
    "reset",
    "gridReverse",
    "smartMode",
)
"""Fields in ``properties``; ``version`` (top level) is watched too."""
KEEP_CHANGES: Final = 50
MAX_VALUES: Final = 20
"""Per field at most this many distinct values with their time (a field that counts is cut off)."""


class FieldWatch:
    """Per set: changes of the watched fields and the time per value."""

    def __init__(self) -> None:
        self.last: dict[str, Any] = {}
        self.since: dict[str, float] = {}
        self.changes: deque[dict[str, Any]] = deque(maxlen=KEEP_CHANGES)
        self.seconds: dict[str, dict[str, float]] = {}

    def observe(self, raw: Mapping[str, Any], context: Mapping[str, Any], now: float, wall: str) -> None:
        """One report: ``raw`` the full response, ``context`` what the set did (for a change)."""
        props = raw.get("properties")
        if not isinstance(props, Mapping):
            return
        values = {name: props[name] for name in WATCHED if name in props}
        if "version" in raw:
            values["version"] = raw["version"]
        for name, value in values.items():
            if not isinstance(value, int | float | str | bool) and value is not None:
                continue
            previous = self.last.get(name, _MISSING)
            if previous is not _MISSING:
                self._add_time(name, previous, now - self.since[name])
                if previous == value:
                    self.since[name] = now
                    continue
                self.changes.append({"time": wall, "field": name, "old": previous, "new": value, **context})
            self.last[name] = value
            self.since[name] = now

    def _add_time(self, name: str, value: Any, seconds: float) -> None:
        per = self.seconds.setdefault(name, {})
        key = str(value)
        if key not in per and len(per) >= MAX_VALUES:
            return
        per[key] = per.get(key, 0.0) + max(seconds, 0.0)

    def view(self) -> dict[str, Any]:
        return {
            "now": dict(self.last),
            "hours_per_value": {
                name: {value: round(s / 3600, 2) for value, s in sorted(per.items())} for name, per in sorted(self.seconds.items())
            },
            "changes": list(self.changes),
        }


class _Missing:
    pass


_MISSING: Final = _Missing()
