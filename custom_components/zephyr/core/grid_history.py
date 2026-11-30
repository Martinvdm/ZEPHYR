"""Grid power per 30 s for the diagnostics: average, lowest and highest, and per phase when known.

Next to the per-set history (M7a) this shows what the house drew or returned while sets
switched: how well another controller (or ZEPHYR) keeps the meter at zero
(OPDRACHT-sets-naam-fase §4). In memory only, the last 24 h.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from typing import Any, Final

EVERY_S: Final = 30.0
ROWS: Final = 2880
COLUMNS: Final = ("time", "grid_avg_w", "grid_min_w", "grid_max_w")
PHASE_COLUMNS: Final = ("l1_w", "l2_w", "l3_w")


class GridHistory:
    """Collects P1 reports; closes a row every ``EVERY_S`` seconds."""

    def __init__(self, clock: Callable[[], str]) -> None:
        self._clock = clock
        self.rows: deque[list[Any]] = deque(maxlen=ROWS)
        self.phases = False
        """True once any row had power per phase (then the phase columns are shown)."""
        self._start: float | None = None
        self._sum = 0.0
        self._n = 0
        self._min = 0.0
        self._max = 0.0
        self._phase_sum = [0.0, 0.0, 0.0]
        self._phase_n = [0, 0, 0]

    def add(self, now: float, watts: float, phases: Sequence[float | None] = ()) -> None:
        if self._start is None:
            self._start = now
        elif now - self._start >= EVERY_S:
            self._close()
            self._start = now
        if self._n == 0:
            self._min = self._max = watts
        else:
            self._min = min(self._min, watts)
            self._max = max(self._max, watts)
        self._sum += watts
        self._n += 1
        for i, value in enumerate(phases[:3]):
            if value is not None:
                self._phase_sum[i] += value
                self._phase_n[i] += 1

    def _close(self) -> None:
        if self._n == 0:
            return
        row: list[Any] = [self._clock(), round(self._sum / self._n), round(self._min), round(self._max)]
        if any(self._phase_n):
            self.phases = True
        row += [round(s / n) if n else None for s, n in zip(self._phase_sum, self._phase_n, strict=True)]
        self.rows.append(row)
        self._sum, self._n = 0.0, 0
        self._phase_sum = [0.0, 0.0, 0.0]
        self._phase_n = [0, 0, 0]

    def view(self) -> dict[str, Any]:
        if self.phases:
            return {"columns": [*COLUMNS, *PHASE_COLUMNS], "rows": [list(r) for r in self.rows]}
        return {"columns": list(COLUMNS), "rows": [r[: len(COLUMNS)] for r in self.rows]}
