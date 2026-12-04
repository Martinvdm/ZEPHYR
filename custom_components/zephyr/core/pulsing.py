"""Pulsing load (OPDRACHT-accu-naar-net §3.3, §A.3).

An oven or induction hob switching ~2 kW on and off every 20-30 s: following it makes the
battery lag one pulse behind (delivering into the grid when the load just went off, importing
when it came back). While such a pattern runs, the battery holds the base load (the median of
the off phase) instead of following: the pulses come from the grid, nothing goes out (decision
30-11: base load, no extra on top).

The detector works on the house load (grid minus battery), one value per meter sample.
"""

from __future__ import annotations

import itertools
from collections import deque
from dataclasses import dataclass, field
from statistics import median
from typing import Any

WINDOW_S = 300.0
"""Edges are looked at in this window."""
MIN_PULSES = 3
"""At least this many steps up and down in the window."""
PHASE_S = (10.0, 120.0)
"""On and off phase each last this long."""
SIZE_RATIO = 1.5
"""Steps of comparable size: within this factor of the median step."""
EDGE_PART = 0.5
"""A change of this part of ``step_threshold`` is an edge (a smaller step that does not fit, ends it)."""
RELEASE_PERIODS = 2.0
"""Released after this many periods without an edge."""


@dataclass(slots=True)
class _Phase:
    high: bool
    start: float
    values: list[float] = field(default_factory=list)

    @property
    def level(self) -> float:
        return median(self.values) if self.values else 0.0


class PulseDetector:
    def __init__(self, step_threshold: float) -> None:
        self.step_threshold = step_threshold
        self._phases: deque[_Phase] = deque(maxlen=40)
        self._ref: float | None = None
        self.active = False
        self.base_w = 0.0
        self.high_w = 0.0
        self.period_s = 0.0
        self.on_s = 0.0
        self.off_s = 0.0
        self.since: float | None = None
        self.released: str | None = None
        """Why the last pattern ended: ``quiet`` or ``other_step``."""
        self.days: dict[str, dict[str, float]] = {}
        self._day: str | None = None
        self._counted_at: float | None = None

    def reset(self) -> None:
        self._phases.clear()
        self._ref = None
        self._stop(None)

    # --- input ------------------------------------------------------------

    def update(self, now: float, house: float, day: str | None = None) -> bool:
        """One meter sample of the house load (W). True while the pattern runs."""
        self._count(now, day)
        edge = max(1.0, EDGE_PART * self.step_threshold)
        phase = self._phases[-1] if self._phases else None
        if phase is None or self._ref is None:
            self._phases.append(_Phase(high=False, start=now, values=[house]))
            self._ref = house
            return self.active
        if house - self._ref > edge and not phase.high:
            self._phases.append(_Phase(high=True, start=now, values=[house]))
            self._ref = house
            self._edge(now)
        elif self._ref - house > edge and phase.high:
            self._phases.append(_Phase(high=False, start=now, values=[house]))
            self._ref = house
            self._edge(now)
        else:
            phase.values.append(house)
            if len(phase.values) > 600:
                del phase.values[:300]
            # Follow a slow drift within the phase, but a two-sample ramp still makes one edge.
            if abs(house - self._ref) <= edge / 2:
                self._ref = house
        if self.active and now - self._phases[-1].start > RELEASE_PERIODS * self.period_s:
            self._stop("quiet")
        return self.active

    # --- pattern ----------------------------------------------------------

    def _edge(self, now: float) -> None:
        done = list(self._phases)[:-1]  # the last phase has only just started
        new = self._phases[-1]
        sizes = [abs(b.level - a.level) for a, b in itertools.pairwise(done)]
        last = abs(new.values[0] - done[-1].level)
        if self.active:
            ref = median(sizes[-(2 * MIN_PULSES) :]) if sizes else last
            if last < self.step_threshold or not ref / SIZE_RATIO <= last <= ref * SIZE_RATIO:
                self._stop("other_step")
                return
        # The completed phases in the window, with their duration (up to the next edge).
        recent = [(a, b.start - a.start) for a, b in zip(done, [*done[1:], new], strict=False) if now - a.start <= WINDOW_S]
        ups = sum(1 for a, _ in recent if a.high) + new.high
        downs = sum(1 for a, _ in recent[1:] if not a.high) + (not new.high)
        if ups < MIN_PULSES or downs < MIN_PULSES:
            return
        # The first phase in the window may have started long before (the base load all evening).
        timed = recent[1:]
        steps = [*sizes[-(2 * MIN_PULSES - 1) :], last]
        mid = median(steps)
        fits = (
            all(PHASE_S[0] <= d <= PHASE_S[1] for _, d in timed)
            and mid >= self.step_threshold
            and all(mid / SIZE_RATIO <= x <= mid * SIZE_RATIO for x in steps)
        )
        if not fits:
            if self.active:
                self._stop("other_step")
            return
        self.base_w = median(a.level for a, _ in recent if not a.high)
        self.high_w = median(a.level for a, _ in recent if a.high)
        self.on_s = median(d for a, d in timed if a.high)
        self.off_s = median(d for a, d in timed if not a.high)
        self.period_s = self.on_s + self.off_s
        if not self.active:
            self.active = True
            self.since = now
            self.released = None
            if self._day is not None:
                self._today()["episodes"] += 1

    def _stop(self, why: str | None) -> None:
        if self.active:
            self.released = why
        self.active = False
        self.since = None

    # --- day tally --------------------------------------------------------

    def count_export(self, seconds: float, current_w: float, zephyr_w: float) -> None:
        """Shadow mode, while the pattern runs: battery power that went into the grid (W) with the
        current control (measured) and with ZEPHYR (the twin), for the day tally (§A.3)."""
        if not self.active or self._day is None or not 0 < seconds <= 60:
            return
        today = self._today()
        today["export_current_wh"] = today.get("export_current_wh", 0.0) + max(0.0, current_w) * seconds / 3600
        today["export_zephyr_wh"] = today.get("export_zephyr_wh", 0.0) + max(0.0, zephyr_w) * seconds / 3600

    def _today(self) -> dict[str, float]:
        assert self._day is not None
        return self.days.setdefault(self._day, {"episodes": 0, "seconds": 0.0})

    def _count(self, now: float, day: str | None) -> None:
        if day is not None and day != self._day:
            self._day = day
            if self.active:
                self._today()["episodes"] += 1  # an episode over midnight counts on both days
            for old in sorted(self.days)[:-7]:
                del self.days[old]
        if self.active and self._day is not None and self._counted_at is not None:
            self._today()["seconds"] += max(0.0, min(now - self._counted_at, 60.0))
        self._counted_at = now

    def view(self, now: float) -> dict[str, Any]:
        return {
            "active": self.active,
            "since_s": None if self.since is None else round(now - self.since),
            "period_s": round(self.period_s, 1) if self.period_s else None,
            "on_s": round(self.on_s, 1) if self.on_s else None,
            "off_s": round(self.off_s, 1) if self.off_s else None,
            "base_w": round(self.base_w) if self.period_s else None,
            "high_w": round(self.high_w) if self.period_s else None,
            "released": self.released,
            "days": [
                {
                    "day": d,
                    "episodes": int(v["episodes"]),
                    "minutes": round(v["seconds"] / 60, 1),
                    # Shadow: battery into the grid during the episodes, current control against ZEPHYR.
                    **(
                        {
                            "export_current_kwh": round(v["export_current_wh"] / 1000, 3),
                            "export_zephyr_kwh": round(v.get("export_zephyr_wh", 0.0) / 1000, 3),
                            "avoided_kwh": round((v["export_current_wh"] - v.get("export_zephyr_wh", 0.0)) / 1000, 3),
                        }
                        if "export_current_wh" in v
                        else {}
                    ),
                }
                for d, v in sorted(self.days.items())
            ],
        }
