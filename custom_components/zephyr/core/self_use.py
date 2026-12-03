"""Measure the set's own use: standby against awake at 0 W (SPEC-meerdere-sets V16).

ZEPHYR keeps a set in standby for a while, then awake at 0 W (in RAM) for as long, and reads
its own energy counters (battery side and AC side) and the energy in the packs at the start
and end of each phase. The own use of a phase is what went into the set minus what came out:

    (delivered by the battery + taken from the grid) − (charged into the battery + to the house)

per hour, in W. The P1 is not used: the house moves far more than the 5–20 W looked for.
The energy in the packs gives a second figure (its drop per hour).

Pure Python, no Home Assistant.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final

PHASES: Final = ("standby", "awake")
KEYS_IN: Final = ("dc_discharged", "grid_input")
KEYS_OUT: Final = ("dc_charged", "output_home")
MIN_MINUTES, MAX_MINUTES, DEFAULT_MINUTES = 15, 120, 60
SOLAR_STOP_W: Final = 20.0
"""Solar on the set above this stops the measurement: it would hide the own use."""
OFFLINE_STOP_S: Final = 120.0


@dataclass(slots=True)
class Snapshot:
    at: float
    """Monotonic seconds."""
    kwh: dict[str, float]
    pack_kwh: float | None


def snapshot(at: float, kwh: Mapping[str, float], pack_kwh: float | None) -> Snapshot:
    return Snapshot(at, {k: float(kwh.get(k, 0.0)) for k in (*KEYS_IN, *KEYS_OUT)}, pack_kwh)


def phase_watts(start: Snapshot, end: Snapshot) -> dict[str, float | None]:
    """Own use (W) from the counters and from the packs over one phase."""
    hours = (end.at - start.at) / 3600
    if hours <= 0:
        return {"counters_w": None, "packs_w": None, "hours": 0.0}
    delta = {k: end.kwh[k] - start.kwh[k] for k in start.kwh}
    used = sum(delta[k] for k in KEYS_IN) - sum(delta[k] for k in KEYS_OUT)
    packs = None
    if start.pack_kwh is not None and end.pack_kwh is not None:
        packs = round((start.pack_kwh - end.pack_kwh) * 1000 / hours, 1)
    return {
        "counters_w": round(used * 1000 / hours, 1),
        "packs_w": packs,
        "hours": round(hours, 3),
        **{f"{k}_wh": round(v * 1000, 1) for k, v in delta.items()},
    }


@dataclass(slots=True)
class Measurement:
    minutes: int
    started: str
    """ISO time (UTC)."""
    phase: str = "standby"
    phase_start: float = 0.0
    starts: dict[str, Snapshot] = field(default_factory=dict)
    """Per set: the snapshot at the start of the current phase."""
    results: dict[str, dict[str, dict[str, float | None]]] = field(default_factory=dict)
    """Per set, per phase: ``phase_watts``."""
    stopped: str | None = None
    """Why it stopped early (``live``, ``mode``, ``solar``, ``offline``, ``user``, ``restart``)."""
    finished: str | None = None

    def summary(self) -> dict[str, Any]:
        """Per set standby, awake and the difference (counters first, packs as a check)."""
        sets: dict[str, Any] = {}
        for key, phases in self.results.items():
            standby, awake = phases.get("standby", {}), phases.get("awake", {})
            s, a = standby.get("counters_w"), awake.get("counters_w")
            sets[key] = {
                "standby_w": s,
                "awake_w": a,
                "extra_awake_w": None if s is None or a is None else round(a - s, 1),
                "standby_packs_w": standby.get("packs_w"),
                "awake_packs_w": awake.get("packs_w"),
                "phases": phases,
            }
        # OPDRACHT-herstart-standby §3.2.1: a measurement in which nothing moved (every counter and
        # the packs 0) is no measurement: the set's power counters do not see its own use, and an
        # hour's use is below the packs' 1 % step. Not complete, not used.
        no_data = bool(self.results) and all(_all_zero(phase) for phases in self.results.values() for phase in phases.values())
        complete = self.stopped is None and self.finished is not None and len(self.results) > 0 and not no_data
        return {
            "minutes": self.minutes,
            "started": self.started,
            "finished": self.finished,
            "stopped": self.stopped,
            "complete": complete,
            "reason": "no_data" if no_data else None,
            "sets": sets,
        }


def _all_zero(phase: Mapping[str, float | None]) -> bool:
    values = [v for k, v in phase.items() if k != "hours"]
    return all(v is None or v == 0 for v in values)
