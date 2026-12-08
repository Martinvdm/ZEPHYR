"""Grid limit while charging from the grid (OPDRACHT-max-vermogen-en-netgrens B, SPEC-meerdere-sets §7.3).

The planner charges from the grid at night (L) at full power, on top of what the house uses. On a
small connection (a tester: 1 × 35 A, peaks of 8.5–9 kW already) that can overload the main fuse.

While charging from the grid, the guard watches the current per phase:
- above I_max = fuse × margin for 5 s: charging goes down by (excess × voltage) + 200 W;
- back up only after 60 s below 85 % of I_max, in steps of 200 W (one every 10 s).

The current per phase comes from a current sensor, else power ÷ measured voltage, else power ÷
230 V. Optionally a limit in W on the total grid import (B25) works the same way. Pure.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

NOMINAL_V: Final = 230.0
OVER_FOR: Final = 5.0
"""s above the limit before charging goes down."""
CALM_FOR: Final = 60.0
"""s below ``CALM_SHARE`` of the limit before charging goes up again."""
CALM_SHARE: Final = 0.85
STEP_W: Final = 200.0
STEP_EVERY: Final = 10.0
MARGIN_W: Final = 200.0


@dataclass(frozen=True, slots=True)
class PhaseReading:
    """One phase now: current (A) when a sensor has it, else power (W, + import) and voltage."""

    current: float | None = None
    power: float | None = None
    voltage: float | None = None

    def amps(self) -> float | None:
        if self.current is not None:
            return self.current
        if self.power is None:
            return None
        volts = self.voltage if self.voltage and self.voltage > 100 else NOMINAL_V
        return self.power / volts

    @property
    def volts(self) -> float:
        return self.voltage if self.voltage and self.voltage > 100 else NOMINAL_V


PHASES: Final = ("L1", "L2", "L3")


@dataclass
class _PhaseState:
    over_since: float | None = None
    calm_since: float | None = None
    raised_at: float = -1e9
    cap: float | None = None


@dataclass
class GridGuard:
    fuse_a: float = 25.0
    margin: float = 90.0
    """% of the fuse that may be used."""
    max_import_w: float | None = None
    cap: float | None = None
    """W the sets may charge from the grid now; None: no limit."""
    _over_since: float | None = None
    _calm_since: float | None = None
    _raised_at: float = -1e9
    interventions: dict[str, int] = field(default_factory=dict)
    """Per day: how often charging was lowered."""
    peak_a: dict[str, float] = field(default_factory=dict)
    """Per day: the highest phase current seen while charging from the grid."""
    _phase: dict[str, _PhaseState] = field(default_factory=dict)

    @property
    def limit_a(self) -> float:
        return self.fuse_a * self.margin / 100

    def configure(self, fuse_a: float, margin: float, max_import_w: float | None) -> None:
        self.fuse_a, self.margin, self.max_import_w = fuse_a, margin, max_import_w

    def step(
        self, now: float, phases: Sequence[PhaseReading], grid_w: float | None, charging_w: float, day: str | None = None
    ) -> float | None:
        """The cap (W) for charging from the grid now. ``charging_w``: what the sets charge now
        (W); ``grid_w``: the total grid power (+ import). Call only while charging from the grid;
        ``reset`` when it stops."""
        excess_w = 0.0
        share = 0.0
        amps = [(a, p.volts) for p in phases if (a := p.amps()) is not None]
        if not amps and grid_w is not None and len(phases) <= 1:
            # One phase: the total. Three phases without readings per phase: only the import
            # limit in W (spreading the total over the phases would hide the busiest one).
            amps = [(grid_w / NOMINAL_V, NOMINAL_V)]
        for current, volts in amps:
            excess_w = max(excess_w, (current - self.limit_a) * volts)
            share = max(share, current / self.limit_a if self.limit_a > 0 else 0.0)
            if day is not None:
                self.peak_a[day] = round(max(self.peak_a.get(day, 0.0), current), 1)
        if self.max_import_w is not None and grid_w is not None:
            excess_w = max(excess_w, grid_w - self.max_import_w)
            share = max(share, grid_w / self.max_import_w if self.max_import_w > 0 else 0.0)

        if excess_w > 0:
            self._calm_since = None
            self._over_since = self._over_since if self._over_since is not None else now
            if now - self._over_since >= OVER_FOR:
                base = charging_w if self.cap is None else min(self.cap, charging_w)
                self.cap = max(0.0, base - excess_w - MARGIN_W)
                self._over_since = now  # a next cut only after another 5 s above
                if day is not None:
                    self.interventions[day] = self.interventions.get(day, 0) + 1
            return self.cap
        self._over_since = None
        if self.cap is None:
            return None
        if share < CALM_SHARE:
            self._calm_since = self._calm_since if self._calm_since is not None else now
            if now - self._calm_since >= CALM_FOR and now - self._raised_at >= STEP_EVERY:
                self.cap += STEP_W
                self._raised_at = now
        else:
            self._calm_since = None
        return self.cap

    def step_phases(
        self, now: float, phases: Sequence[PhaseReading], charging: Mapping[str, float], day: str | None = None
    ) -> dict[str, float]:
        """OPDRACHT-sets-naam-fase / SPEC-meerdere-sets §7.3 with sets on different phases: a cap
        per phase (``L1``..``L3``) for the sets charging on that phase. ``charging``: W the sets
        on each phase charge now (sets with an unknown phase already added to the busiest one).
        Same timing as ``step``; only the phase that is over the limit is lowered."""
        caps: dict[str, float] = {}
        for index, reading in enumerate(phases[:3]):
            name = PHASES[index]
            state = self._phase.setdefault(name, _PhaseState())
            current = reading.amps()
            if current is None:
                continue
            if day is not None:
                self.peak_a[day] = round(max(self.peak_a.get(day, 0.0), current), 1)
            excess_w = (current - self.limit_a) * reading.volts
            share = current / self.limit_a if self.limit_a > 0 else 0.0
            if excess_w > 0:
                state.calm_since = None
                state.over_since = state.over_since if state.over_since is not None else now
                if now - state.over_since >= OVER_FOR:
                    own = charging.get(name, 0.0)
                    base = own if state.cap is None else min(state.cap, own)
                    state.cap = max(0.0, base - excess_w - MARGIN_W)
                    state.over_since = now
                    if day is not None:
                        self.interventions[day] = self.interventions.get(day, 0) + 1
            else:
                state.over_since = None
                if state.cap is not None and share < CALM_SHARE:
                    state.calm_since = state.calm_since if state.calm_since is not None else now
                    if now - state.calm_since >= CALM_FOR and now - state.raised_at >= STEP_EVERY:
                        state.cap += STEP_W
                        state.raised_at = now
                elif state.cap is not None:
                    state.calm_since = None
            if state.cap is not None:
                if state.cap >= charging.get(name, 0.0) + STEP_W and excess_w <= 0 and share < CALM_SHARE:
                    state.cap = None  # back above what the sets on it want: lifted
                else:
                    caps[name] = state.cap
        return caps

    def release(self, wanted_w: float) -> None:
        """Lift the cap once it reached what is wanted anyway."""
        if self.cap is not None and self.cap >= wanted_w:
            self.cap = None

    def reset(self) -> None:
        self.cap = None
        self._over_since = None
        self._calm_since = None
        self._phase.clear()

    def view(self) -> dict[str, Any]:
        for store in (self.interventions, self.peak_a):
            for day in sorted(store)[:-7]:
                del store[day]
        return {
            "fuse_a": self.fuse_a,
            "margin": self.margin,
            "limit_a": round(self.limit_a, 1),
            "max_import_w": self.max_import_w,
            "cap_w": None if self.cap is None else round(self.cap),
            "phase_caps_w": {p: round(st.cap) for p, st in sorted(self._phase.items()) if st.cap is not None},
            "interventions": dict(self.interventions),
            "peak_a": dict(self.peak_a),
        }


def headroom(
    phases: Sequence[PhaseReading],
    grid_w: float | None,
    limit_a: float,
    max_import_w: float | None = None,
    peak_room_w: float | None = None,
) -> tuple[float | None, list[float | None]]:
    """How many W more may come from the grid now (SPEC-zephyr-control Z4), and per phase.

    Per phase: (fuse × margin − current) × volts, from the readings per phase (one phase: the
    total). The whole: the smallest phase times the number of phases (a load spread over them, as
    a three-phase EV charger), within the maximum import and what the peak target leaves for this
    quarter. None: nothing known (no grid reading)."""
    per_phase: list[float | None] = []
    for p in phases:
        amps = p.amps()
        per_phase.append(None if amps is None else round((limit_a - amps) * p.volts))
    if len(phases) <= 1 and not any(v is not None for v in per_phase) and grid_w is not None:
        per_phase = [round((limit_a - grid_w / NOMINAL_V) * NOMINAL_V)]
    known = [v for v in per_phase if v is not None]
    rooms: list[float] = []
    if known:
        rooms.append(min(known) * max(len(per_phase), 1))
    if max_import_w is not None and grid_w is not None:
        rooms.append(max_import_w - grid_w)
    if peak_room_w is not None:
        rooms.append(peak_room_w)
    if not rooms:
        return None, per_phase
    return round(max(min(rooms), 0.0)), per_phase
