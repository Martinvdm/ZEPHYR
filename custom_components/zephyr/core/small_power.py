"""Small power: the measurement with one button and the passive count (OPDRACHT-meting-klein-vermogen, W9).

The measurement runs a fixed series of small setpoints in shadow mode, 60 s each with 20 s at 0 W
in RAM between them and one standby (flash) at the end. ``preflight`` says why it cannot start,
``abort_reason`` why it stops, ``proposal`` reads the smallest sensible power per direction from
the summaries (MEET-W9 §5). ``PassiveBands`` counts, per band of small limits, whether a set reaches
what is asked, whoever wrote the limit.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

STEPS: Final[tuple[tuple[int, float], ...]] = (
    (-150, 60.0),
    (-100, 60.0),
    (-75, 60.0),
    (-50, 60.0),
    (-30, 60.0),
    (100, 60.0),
    (50, 60.0),
)
"""(W, seconds): + charging from the grid, − delivering. A constant, to adjust per model later."""
PAUSE_S: Final = 20.0
"""0 W in RAM at the change from delivering to charging (no standby: that costs a flash write).
Steps in the same direction follow each other without a pause: at 0 W a set opens its relay by
itself, and the next step then starts cold (first measurement 4-12, F.3)."""

SOC_START: Final = (30.0, 80.0)
SOC_ABORT: Final = (25.0, 85.0)
SOLAR_MAX_W: Final = 10.0
HOUSE_MIN_W: Final = 150.0
FOREIGN_S: Final = 300.0
FLASH_MAX_1H: Final = 7
LOAD_JUMP_W: Final = 200.0

WITHIN_W: Final = 10.0
WITHIN_SHARE: Final = 0.10
STDEV_MAX_W: Final = 10.0
EFFICIENCY_MIN: Final = 0.80

REFUSALS: Final = ("live", "fault", "soc", "solar", "low_load", "p1", "foreign", "busy", "flash", "no_sets")
ABORTS: Final = ("foreign", "p1", "load_jump", "soc", "fault", "restart", "user", "offline")


@dataclass(frozen=True, slots=True)
class ForeignChange:
    """A limit change by another system, seen in shadow mode."""

    at: float
    """Monotonic time."""
    set: str
    limit: str
    """``output`` (delivering) or ``input`` (charging)."""
    from_w: int
    to_w: int


FOREIGN_WINDOW_S: Final = 900.0
"""``count_15m``: changes in this window."""


def foreign_detail(changes: Sequence[ForeignChange], now: float) -> dict[str, Any]:
    """OPDRACHT-klein-vermogen-vreemde-sturing: the latest change, how long to wait and how many in 15 min."""
    if not changes:
        return {}
    last = max(changes, key=lambda c: c.at)
    age = max(0.0, now - last.at)
    return {
        "set": last.set,
        "age_s": round(age),
        "wait_s": round(max(0.0, FOREIGN_S - age)),
        "limit": last.limit,
        "from_w": last.from_w,
        "to_w": last.to_w,
        "count_15m": sum(1 for c in changes if now - c.at <= FOREIGN_WINDOW_S),
    }


@dataclass(frozen=True, slots=True)
class SetCheck:
    """What the preflight needs of one set."""

    online: bool
    fault: bool
    soc: float | None
    solar_w: float
    flash_1h: int
    foreign_age_s: float | None
    """Seconds since another system last changed this set's limits; None = never seen."""


def preflight(*, shadow: bool, sets: Sequence[SetCheck], house_w: float | None, p1_ok: bool, busy: bool) -> list[dict[str, Any]]:
    """Why the measurement cannot start: a list of ``{"code", ...values}`` (empty = it can)."""
    out: list[dict[str, Any]] = []
    if not shadow:
        out.append({"code": "live"})
    online = [s for s in sets if s.online]
    if not online:
        out.append({"code": "no_sets"})
    if any(s.fault for s in online):
        out.append({"code": "fault"})
    socs = [s.soc for s in online if s.soc is not None]
    if online and (len(socs) < len(online) or any(not SOC_START[0] <= v <= SOC_START[1] for v in socs)):
        out.append({"code": "soc", "soc": None if not socs else round(min(socs) if min(socs) < SOC_START[0] else max(socs))})
    solar = sum(s.solar_w for s in online)
    if solar >= SOLAR_MAX_W:
        out.append({"code": "solar", "solar_w": round(solar)})
    if not p1_ok:
        out.append({"code": "p1"})
    elif house_w is None or house_w < HOUSE_MIN_W:
        out.append({"code": "low_load", "house_w": None if house_w is None else round(house_w)})
    if any(s.foreign_age_s is not None and s.foreign_age_s <= FOREIGN_S for s in online):
        out.append({"code": "foreign"})
    if busy:
        out.append({"code": "busy"})
    if any(s.flash_1h > FLASH_MAX_1H for s in online):
        out.append({"code": "flash"})
    return out


def abort_reason(
    *, foreign: bool, p1_ok: bool, soc: Sequence[float | None], fault: bool, online: bool, house_w: Sequence[float]
) -> str | None:
    """Why a running measurement stops now (None = it goes on). ``house_w``: the house load seen in this step."""
    if foreign:
        return "foreign"
    if not online:
        return "offline"
    if fault:
        return "fault"
    if not p1_ok:
        return "p1"
    if any(v is None or not SOC_ABORT[0] <= v <= SOC_ABORT[1] for v in soc):
        return "soc"
    if load_jump(house_w):
        return "load_jump"
    return None


def load_jump(house_w: Sequence[float]) -> bool:
    """The house load per new P1 measurement in this step (P1 minus the battery at the moment of
    the measurement, the first one after a change left out): a jump only when the last two both
    differ more than ``LOAD_JUMP_W`` from the first (F.1: one late or odd reading is no jump)."""
    if len(house_w) < 3:
        return False
    first = house_w[0]
    return all(abs(v - first) > LOAD_JUMP_W for v in house_w[-2:])


def step_ok(summary: Mapping[str, Any]) -> bool:
    """MEET-W9 §5: within ±10 W (or ±10 %), standard deviation below 10 W, efficiency at least 80 %."""
    power = abs(int(summary.get("power") or 0))
    if not power or not summary.get("samples"):
        return False
    deviation = summary.get("deviation_w")
    stdev = summary.get("stdev_w")
    efficiency = summary.get("efficiency")
    if deviation is None or stdev is None:
        return False
    if abs(float(deviation)) > max(WITHIN_W, power * WITHIN_SHARE) or float(stdev) >= STDEV_MAX_W:
        return False
    return efficiency is None or float(efficiency) >= EFFICIENCY_MIN


def partial(steps: Sequence[Mapping[str, Any]], series: Sequence[tuple[int, float]] = STEPS) -> dict[str, Any]:
    """An aborted run (F.2): per direction down to which power it passed, and whether every lower
    step of the series was tested. Not a proposal: lower may well work."""
    out: dict[str, Any] = {}
    tested = {int(s.get("power") or 0) for s in steps if s.get("samples")}
    for direction, sign in (("deliver", -1), ("charge", 1)):
        good = [abs(int(s["power"])) for s in steps if int(s.get("power") or 0) * sign > 0 and step_ok(s)]
        lowest = min(good) if good else None
        lower = [p for p, _ in series if p * sign > 0 and (lowest is None or abs(p) < lowest)]
        out[direction] = {"ok_down_to": lowest, "lower_tested": all(p in tested for p in lower)}
    return out


def proposal(steps: Sequence[Mapping[str, Any]]) -> dict[str, int | None]:
    """Per direction the smallest step that passes ``step_ok``; None when none does."""
    out: dict[str, int | None] = {"deliver": None, "charge": None}
    for direction, sign in (("deliver", -1), ("charge", 1)):
        good = [abs(int(s["power"])) for s in steps if int(s.get("power") or 0) * sign > 0 and step_ok(s)]
        out[direction] = min(good) if good else None
    return out


# --- passive ---------------------------------------------------------------------------------

BANDS: Final[tuple[tuple[int, int], ...]] = ((1, 30), (30, 60), (60, 100), (100, 150))
STABLE_S: Final = 20.0
"""A limit counts once it has stood this long unchanged."""
KEEP_DAYS: Final = 30
KEEP_SAMPLES: Final = 400
"""Per band and direction at most this many samples (the last 30 days)."""


def band_of(limit: float) -> str | None:
    for lo, hi in BANDS:
        if lo <= limit < hi:
            return f"{lo}-{hi}"
    return None


def within(asked: float, reached: float) -> bool:
    return abs(reached - asked) <= max(WITHIN_W, asked * WITHIN_SHARE)


@dataclass
class _Run:
    direction: str
    limit: int
    since: float
    reached: list[float] = field(default_factory=list)
    dc: list[float] = field(default_factory=list)
    counted: bool = False


class PassiveBands:
    """One set: per small limit that stands ≥ 20 s, one sample of what the set reached (AC)."""

    def __init__(self) -> None:
        self.samples: dict[str, list[list[Any]]] = {}
        """``"<direction> <band>"`` → [[day, asked, reached, efficiency or None], ...]."""
        self._run: _Run | None = None

    def update(
        self, at: float, day: str, ac_mode: int | None, input_limit: int, output_limit: int, ac_w: float, dc_w: float | None
    ) -> None:
        """One report. ``ac_mode`` 1 charge (``input_limit``), 2 deliver (``output_limit``); ``ac_w`` reached, positive."""
        if ac_mode == 1 and 0 < input_limit < BANDS[-1][1]:
            direction, limit = "charge", int(input_limit)
        elif ac_mode == 2 and 0 < output_limit < BANDS[-1][1]:
            direction, limit = "deliver", int(output_limit)
        else:
            self._run = None
            return
        run = self._run
        if run is None or run.direction != direction or run.limit != limit:
            self._run = _Run(direction, limit, at)
            return
        if at - run.since < STABLE_S / 2:
            return  # the set is still settling
        run.reached.append(ac_w)
        if dc_w is not None:
            run.dc.append(dc_w)
        if not run.counted and at - run.since >= STABLE_S:
            run.counted = True
            self._count(day, run)

    def _count(self, day: str, run: _Run) -> None:
        band = band_of(run.limit)
        if band is None or not run.reached:
            return
        reached = statistics.median(run.reached)
        efficiency = None
        if run.dc and reached > 0:
            dc = statistics.median(run.dc)
            if dc > 0:
                efficiency = round(reached / dc if run.direction == "deliver" else dc / reached, 3)
        items = self.samples.setdefault(f"{run.direction} {band}", [])
        items.append([day, run.limit, round(reached, 1), efficiency])
        del items[:-KEEP_SAMPLES]

    def prune(self, oldest_day: str) -> None:
        for key in list(self.samples):
            self.samples[key] = [s for s in self.samples[key] if s[0] >= oldest_day]
            if not self.samples[key]:
                del self.samples[key]

    def view(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for key in sorted(self.samples):
            items = self.samples[key]
            ratios = [s[2] / s[1] for s in items if s[1]]
            effs = [s[3] for s in items if s[3] is not None]
            out[key] = {
                "count": len(items),
                "within_share": round(sum(1 for s in items if within(s[1], s[2])) / len(items), 3),
                "median_ratio": round(statistics.median(ratios), 3) if ratios else None,
                "efficiency_indicative": round(statistics.median(effs), 3) if effs else None,
                "last": items[-1][0],
            }
        return out

    def as_dict(self) -> dict[str, Any]:
        return {"samples": self.samples}

    def restore(self, data: Any) -> None:
        samples = data.get("samples") if isinstance(data, Mapping) else None
        if isinstance(samples, Mapping):
            self.samples = {
                str(k): [list(s) for s in v if isinstance(s, list | tuple) and len(s) == 4]
                for k, v in samples.items()
                if isinstance(v, list)
            }
