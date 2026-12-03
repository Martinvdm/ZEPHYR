"""When a sensor writes a new state to Home Assistant (OPDRACHT-recorder-belasting).

Every state written is a row in the recorder. ZEPHYR regulates on every P1 reading, but a
graph does not need a new power value every second. These rules decide what is written; the
control itself keeps working on every reading.

Pure Python.
"""

from __future__ import annotations

from typing import Final

POWER_MIN_W: Final = 10.0
POWER_MIN_SHARE: Final = 0.02
POWER_EVERY_S: Final = 10.0
MIN_GAP_S: Final = 1.0
SLOW_EVERY_S: Final = 300.0
RSSI_MIN_DB: Final = 3.0


class PowerThrottle:
    """A power: a new state when it moved ≥ 10 W and ≥ 2 %, changed sign or reached 0, or after
    10 s with another value; never twice within 1 s."""

    __slots__ = ("_at", "_last")

    def __init__(self) -> None:
        self._last: float | None = None
        self._at: float | None = None

    def should_write(self, value: float | None, now: float) -> bool:
        if self._at is None or value is None or self._last is None:
            changed = self._at is None or value != self._last
        elif now - self._at < MIN_GAP_S or value == self._last:
            changed = False
        else:
            diff = abs(value - self._last)
            sign = (value > 0) - (value < 0)
            last_sign = (self._last > 0) - (self._last < 0)
            changed = (
                sign != last_sign or (diff >= POWER_MIN_W and diff >= POWER_MIN_SHARE * abs(self._last)) or now - self._at >= POWER_EVERY_S
            )
        if changed:
            self._last, self._at = value, now
        return changed

    def written(self, value: float | None, now: float) -> None:
        """A state was written for another reason (e.g. the set went offline): count from it."""
        self._last, self._at = value, now


class SlowThrottle:
    """A 24-hour counter: at most once per 5 min, and the first change after a pause of ≥ 5 min."""

    __slots__ = ("_at", "_last")

    def __init__(self) -> None:
        self._last: object = None
        self._at: float | None = None

    def should_write(self, value: object, now: float) -> bool:
        if value == self._last and self._at is not None:
            return False
        if self._at is not None and now - self._at < SLOW_EVERY_S and self._last is not None and value is not None:
            return False
        self._last, self._at = value, now
        return True


class RssiThrottle:
    """Wifi signal: a new state at ≥ 3 dB from the last one written, else the mean over 5 min."""

    __slots__ = ("_at", "_last", "_n", "_sum")

    def __init__(self) -> None:
        self._last: float | None = None
        self._at: float | None = None
        self._sum = 0.0
        self._n = 0

    def value(self, value: float | None, now: float) -> tuple[bool, float | None]:
        """(write now, the value to write)."""
        if value is None:
            changed = self._last is not None
            if changed:
                self._last, self._at, self._sum, self._n = None, now, 0.0, 0
            return changed, None
        self._sum += value
        self._n += 1
        if self._last is None or self._at is None or abs(value - self._last) >= RSSI_MIN_DB:
            self._last, self._at, self._sum, self._n = value, now, 0.0, 0
            return True, value
        if now - self._at >= SLOW_EVERY_S:
            mean = round(self._sum / self._n)
            self._sum, self._n, self._at = 0.0, 0, now
            if mean != self._last:
                self._last = mean
                return True, mean
        return False, self._last
