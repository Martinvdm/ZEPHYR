"""Virtual set for shadow mode: what the grid would do if ZEPHYR were in control.

In shadow mode another system drives the real set. Computing from the real set's
power makes the controller chase that system's decisions and never close its own
loop: every step corrects an error it did not cause, so the counted writes and
direction swaps say little about live control (seen: ~400 "writes" per hour).

The twin instead takes ZEPHYR's own commands and behaves like a set (start-up,
ramp, report lag, the same model as ``sim/device.py``). The engine then works
with a virtual grid::

    P1_virtual(τ) = P1_measured(τ) − real set power(τ) + twin power(τ)

The house and the solar panels stay real; only the battery is swapped. The SOC,
temperatures and limits come from the real set.

The real set's power is only known from its last report, which shows the set
as it was 1-3 s ago (poll interval plus the set's own report lag). Mixing that
with the P1 of *now* put every change of the other system into the virtual
grid as a short spike, which the controller chased (simulation: 166-303 writes
against 98 live). So P1 and the twin are taken ``twin_delay`` (1.5 s) earlier,
from their history: a picture as if the meter were that much slower, and the
controller waits that much longer after a command (``extra_settle``).
Simulation with another controller driving the set: 86-110 writes, 98 live;
grid import and export within a few Wh per half hour.

Own state of charge (OPDRACHT-tweeling-soc-profiel §2.1): the twin keeps its own energy content,
started from the real set and changed by its own power (in × η_in, out ÷ η_out). Its full and empty
follow that content, not the real SOC: a twin that delivers while the real set stands still runs
empty, as a live set would. It is set equal to the real set again at local midnight and whenever
the real set becomes full or empty (``resyncs``: how far the twin had drifted). The planner keeps
using the real SOC. No own use in standby (V16: not measurable, < ~7 W).

Known limits: the delay is an estimate (the real poll age varies); the set's
own PV inputs are counted with the real set.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, replace
from typing import Any

from .energy_counters import ETA_IN, ETA_OUT
from .models import AcMode, PackState, SetReport
from .settings import Settings

RAMP_DOWN = 2000.0
"""W/s a set needs to ramp down (measured: much faster than up)."""


@dataclass(slots=True)
class TwinSet:
    """One virtual set, following the commands ZEPHYR would send."""

    settings: Settings
    power: float = 0.0
    """AC power now, + charging."""
    ac_mode: AcMode = AcMode.CHARGE
    input_limit: int = 0
    output_limit: int = 0
    smart_mode: int = 1
    min_soc: float | None = None
    max_soc: float | None = None
    standby: bool = True
    capacity_kwh: float = 0.0
    """Usable capacity of the real set (0: unknown, then the real SOC is used)."""
    energy_kwh: float | None = None
    """Own energy content (kWh); None until the first report with a capacity."""
    charged_wh: float = 0.0
    """AC energy into the twin since the start (Wh)."""
    delivered_wh: float = 0.0
    resyncs: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=20))
    startup_time: float | None = None
    """The model's measured start time (s); None = ``settings.startup_time`` (M7b toets 2-12)."""
    _real_edge: str | None = None
    """``full`` / ``empty`` while the real set is there (a resync happens on the way in)."""
    _wake_at: float | None = None
    _at: float | None = None
    _history: deque[tuple[float, float]] = field(default_factory=lambda: deque(maxlen=200))

    def adopt(self, now: float, power: float) -> None:
        """Run at ``power`` right away, as the real set does (the distributor's takeover, M7b)."""
        self.advance(now)
        self.standby = False
        self._wake_at = None
        self.smart_mode = 1
        self.power = power
        if power > 0:
            self.ac_mode, self.input_limit, self.output_limit = AcMode.CHARGE, round(power), 0
        elif power < 0:
            self.ac_mode, self.input_limit, self.output_limit = AcMode.DELIVER, 0, round(-power)

    def apply(self, now: float, props: dict[str, int]) -> None:
        """A command ZEPHYR would have sent."""
        self.advance(now)
        if "minSoc" in props:
            self.min_soc = props["minSoc"] / 10
        if "socSet" in props:
            self.max_soc = props["socSet"] / 10
        if "acMode" in props:
            self.ac_mode = AcMode(props["acMode"])
        self.input_limit = props.get("inputLimit", self.input_limit)
        self.output_limit = props.get("outputLimit", self.output_limit)
        self.smart_mode = props.get("smartMode", self.smart_mode)
        if self.input_limit == 0 and self.output_limit == 0 and self.smart_mode == 0:
            self.standby = True
            self._wake_at = None
        elif self.standby and (self.input_limit or self.output_limit):
            self.standby = False
            self._wake_at = now + (self.startup_time if self.startup_time is not None else self.settings.startup_time)

    def _target(self, now: float) -> float:
        if self.standby or (self._wake_at is not None and now < self._wake_at):
            return 0.0
        if self.ac_mode is AcMode.CHARGE:
            return float(self.input_limit)
        return -float(self.output_limit)

    def advance(self, now: float) -> float:
        """Move the power towards the command up to ``now``; returns the power."""
        if self._at is None:
            self._at = now
        dt = now - self._at
        if dt > 0:
            self._integrate(dt)
            target = self._target(now)
            if self._blocked(target):
                target = 0.0
            if target * self.power < 0:
                target = 0.0  # through zero on a change of direction
            up = abs(target) > abs(self.power)
            step = (self.settings.ramp_up_rate if up else RAMP_DOWN) * dt
            diff = target - self.power
            self.power = target if abs(diff) <= step else self.power + step * (1 if diff > 0 else -1)
            self._at = now
        if not self._history or self._history[-1][0] < now:
            self._history.append((now, self.power))
        return self.power

    def _integrate(self, dt: float) -> None:
        """The energy of the power held over ``dt`` seconds; an empty or full twin stops (as a set does)."""
        wh = self.power * dt / 3600
        if self.energy_kwh is not None and self.capacity_kwh > 0:
            kwh = wh / 1000
            change = kwh * ETA_IN if kwh > 0 else kwh / ETA_OUT
            room = self.capacity_kwh - self.energy_kwh if change > 0 else self.energy_kwh
            if abs(change) > room:
                wh *= room / abs(change) if change else 0.0
                change = room if change > 0 else -room
                self.power = 0.0
            self.energy_kwh = min(max(self.energy_kwh + change, 0.0), self.capacity_kwh)
        if wh > 0:
            self.charged_wh += wh
        else:
            self.delivered_wh -= wh

    def _blocked(self, target: float) -> bool:
        """The own content does not allow ``target`` (empty and delivering, full and charging)."""
        if self.energy_kwh is None or self.capacity_kwh <= 0:
            return False
        if target < 0:
            return self.energy_kwh <= 1e-9
        return target > 0 and self.energy_kwh >= self.capacity_kwh - 1e-9

    @property
    def soc(self) -> float | None:
        """Own state of charge in % (None: not known yet)."""
        if self.energy_kwh is None or self.capacity_kwh <= 0:
            return None
        return self.energy_kwh / self.capacity_kwh * 100

    def resync(self, real: SetReport, reason: str, at: str | None = None) -> None:
        """Set the content equal to the real set; remember how far the twin had drifted."""
        if self.capacity_kwh <= 0:
            return
        real_kwh = real.soc / 100 * self.capacity_kwh
        if self.energy_kwh is not None:
            self.resyncs.append({"at": at, "reason": reason, "twin_kwh": round(self.energy_kwh, 3), "real_kwh": round(real_kwh, 3)})
        self.energy_kwh = real_kwh

    def _check_real(self, real: SetReport, at: str | None) -> None:
        """Start from the real set; resync when it becomes full or empty."""
        if self.capacity_kwh <= 0:
            return
        start = self.energy_kwh is None
        if start:
            self.energy_kwh = real.soc / 100 * self.capacity_kwh
        top = real.max_soc if real.max_soc is not None else 100.0
        bottom = real.min_soc if real.min_soc is not None else 0.0
        edge = (
            "full"
            if real.soc >= min(top, 100.0) - 0.5 or real.soc_limit_charge_stopped
            else "empty"
            if real.soc <= bottom + 0.5 or real.soc_limit_discharge_stopped
            else None
        )
        if edge is not None and edge != self._real_edge and not start:
            self.resync(real, edge, at)
        self._real_edge = edge

    def power_at(self, now: float, t: float) -> float:
        """The power at an earlier time ``t`` (from the history)."""
        self.advance(now)
        value = self._history[0][1] if self._history else 0.0
        for at, p in self._history:
            if at <= t:
                value = p
            else:
                break
        return value

    def reported(self, now: float) -> float:
        """The power as the set would report it (``report_lag`` behind)."""
        return self.power_at(now, now - self.settings.report_lag)

    def view(self, real: SetReport, now: float, at: str | None = None) -> SetReport:
        """The real report with the battery (power and, with a capacity, SOC) swapped for the twin."""
        self.advance(now)
        self._check_real(real, at)
        soc = self.soc
        p = self.reported(now)
        charge, deliver = max(p, 0.0), max(-p, 0.0)
        relay = 0 if self.standby else 2 if self.ac_mode is AcMode.CHARGE else 1
        view = replace(
            real,
            battery_power_ac=p,
            grid_input_power=charge,
            output_home_power=deliver,
            charge_power_ac=charge,
            deliver_power_ac=deliver,
            ac_mode=self.ac_mode,
            input_limit=self.input_limit,
            output_limit=self.output_limit,
            smart_mode=self.smart_mode,
            ac_status=relay if real.ac_status is not None else None,
            pack_state=PackState.CHARGING if charge > 20 else PackState.DELIVERING if deliver > 20 else PackState.STANDBY,
            min_soc=self.min_soc if self.min_soc is not None else real.min_soc,
            max_soc=self.max_soc if self.max_soc is not None else real.max_soc,
        )
        if soc is None:
            return view
        return replace(view, soc=soc, soc_limit_charge_stopped=False, soc_limit_discharge_stopped=False)


@dataclass(slots=True)
class GridTally:
    """Import and export in Wh since the start, from the P1 reports."""

    import_wh: float = 0.0
    export_wh: float = 0.0
    _last: tuple[float, float] | None = None

    def add(self, now: float, watts: float) -> None:
        if self._last is not None:
            t, w = self._last
            dt = now - t
            if 0 < dt < 120:  # longer gaps: no data, not a constant
                wh = w * dt / 3600
                if wh > 0:
                    self.import_wh += wh
                else:
                    self.export_wh -= wh
        self._last = (now, watts)
