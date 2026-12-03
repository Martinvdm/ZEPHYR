"""Closed-loop simulation: house + P1 meter + ZephyrEngine + simulated sets."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field

from zephyr_core.engine import Mode, SetView, StepResult, ZephyrEngine
from zephyr_core.planner import Action as PlanAction
from zephyr_core.settings import Settings

from .device import SimSet

Profile = Callable[[float], float]
"""Watts as a function of time in seconds."""


def constant(watts: float) -> Profile:
    return lambda t: watts


def steps(*points: tuple[float, float]) -> Profile:
    """Piecewise constant: (start_time, watts) pairs."""
    pts = sorted(points)

    def f(t: float) -> float:
        value = 0.0
        for start, watts in pts:
            if t >= start:
                value = watts
        return value

    return f


@dataclass
class Trace:
    t: list[float] = field(default_factory=list)
    grid: list[float] = field(default_factory=list)
    battery: list[float] = field(default_factory=list)
    setpoint: list[int] = field(default_factory=list)
    soc: list[float] = field(default_factory=list)
    results: list[tuple[float, StepResult]] = field(default_factory=list)
    shadow: list[tuple[float, StepResult]] = field(default_factory=list)
    """Results of the observer (shadow mode), when there is one."""


@dataclass
class Simulation:
    load: Profile
    solar: Profile = field(default_factory=lambda: constant(0.0))
    sets: list[SimSet] = field(default_factory=lambda: [SimSet()])
    settings: Settings = field(default_factory=lambda: Settings(max_soc=95))
    """The scenarios were written with max SOC 95 % (the default until 0.8.147)."""
    mode: Mode = Mode.ZERO_METER
    p1_interval: float = 1.0
    p1_jitter: float = 0.0
    """The meter interval varies uniformly by up to ± this many seconds (fixed seed)."""
    step_interval: float | None = None
    """How often ZEPHYR steps (Home Assistant: 1 s). None: on every P1 report."""
    p1_noise: float = 1.0
    """A real meter's value moves a little between reports (± this many W, alternating). A perfectly
    steady value looks like a meter that reports every 30 s and more: ZEPHYR would call it too slow."""
    p1_outages: list[tuple[float, float]] = field(default_factory=list)
    p1_change_only_band: float | None = None
    """A P1 sensor that reports only a change (OPDRACHT-p1-stil-in-balans): a grid within ± this
    many W reads as exactly 0 W (import and export both 0.000 kW) and stays silent while it stays 0."""
    """(start, end) periods without P1 reports."""
    poll_interval: float = 2.0
    write_delay: float = 0.2
    dt: float = 0.1
    discharge_blocked: Callable[[float], bool] = field(default_factory=lambda: lambda t: False)
    excluded_load: Callable[[float], float] = field(default_factory=lambda: lambda t: 0.0)
    """W of a load the battery may not feed (B41), as ZEPHYR estimates it."""
    plan_action: Callable[[float], PlanAction | None] | None = None
    """The planner's action at time t (mode Dynamic Forecasting; OPDRACHT-backtest-gesloten-lus)."""
    record: bool = True
    """False: no trace per step (a day per second would be ~170 000 rows); use ``tally``."""
    tally: Callable[[float, float, float, StepResult | None], None] | None = None
    """Called every ``dt`` with (time, grid W, battery W, the engine's result when it stepped now)."""
    observer: ZephyrEngine | None = None
    """A second engine in shadow mode: sees the same P1 and reports, its commands go nowhere."""
    engine: ZephyrEngine = field(init=False)

    def __post_init__(self) -> None:
        self.engine = ZephyrEngine(self.settings, self.mode)

    def grid(self) -> float:
        # + import. Battery power + = charging (takes from the house).
        return self.load(self.now) - self.solar(self.now) + sum(s.power for s in self.sets)

    def run(self, duration: float, start: float = 0.0) -> Trace:
        self.now = start
        trace = Trace()
        next_p1 = start
        next_step = start
        next_poll = start
        rng = random.Random(1)
        p1_count = 0
        last_p1: float | None = None
        last_poll = start
        reports = {i: s.report(start) for i, s in enumerate(self.sets)}
        pending: list[tuple[float, int, dict[str, int]]] = []
        steps_total = round(duration / self.dt)
        for _ in range(steps_total):
            for s in self.sets:
                s.advance(self.now, self.dt)
            for item in [p for p in pending if p[0] <= self.now]:
                pending.remove(item)
                self.sets[item[1]].apply(self.now, item[2])
            if self.now >= next_poll:
                for i, s in enumerate(self.sets):
                    if s.online:
                        reports[i] = s.report(self.now)
                last_poll = self.now
                next_poll += self.poll_interval
            due_step = False
            if self.now >= next_p1:
                next_p1 += self.p1_interval + (rng.uniform(-self.p1_jitter, self.p1_jitter) if self.p1_jitter else 0.0)
                if not any(a <= self.now < b for a, b in self.p1_outages):
                    p1_count += 1
                    measured = self.grid() + (self.p1_noise if p1_count % 2 else -self.p1_noise)
                    band = self.p1_change_only_band
                    silent = False
                    if band is not None:
                        if abs(self.grid()) <= band:
                            measured = 0.0  # import and export both 0.000 kW: no change, no report
                        silent = measured == 0.0 and last_p1 == 0.0
                        last_p1 = measured
                    if not silent:
                        self.engine.p1_reported(self.now, measured)
                        if self.observer is not None:
                            self.observer.p1_reported(self.now, measured)
                due_step = self.step_interval is None
            if self.step_interval is not None and self.now >= next_step:
                next_step += self.step_interval
                due_step = True
            if due_step:
                views = [SetView(str(i), i + 1, reports[i], self.sets[i].online) for i in range(len(self.sets))]
                result = self.engine.step(
                    self.now,
                    views,
                    discharge_blocked=self.discharge_blocked(self.now),
                    excluded_load=self.excluded_load(self.now),
                    plan_action=self.plan_action(self.now) if self.plan_action is not None else None,
                    report_age=self.now - last_poll,
                )
                stepped = result
                for cmd in result.commands:
                    pending.append((self.now + self.write_delay, int(cmd.key), cmd.props))
                if self.record:
                    trace.results.append((self.now, result))
                if self.observer is not None:
                    trace.shadow.append((self.now, self.observer.step(self.now, views)))
                if self.record:
                    trace.setpoint.append(result.setpoint)
                if result.mode_finished:
                    self.engine.set_mode(Mode.ZERO_METER, self.now)
            else:
                stepped = None
            if self.record:
                trace.t.append(self.now)
                trace.grid.append(self.grid())
                trace.battery.append(sum(s.power for s in self.sets))
                trace.soc.append(self.sets[0].soc)
            if self.tally is not None:
                self.tally(self.now, self.grid(), sum(s.power for s in self.sets), stepped)
            self.now = round(self.now + self.dt, 6)
        return trace


def share_within(trace: Trace, target: float, band: float, start: float = 0.0) -> float:
    vals = [g for t, g in zip(trace.t, trace.grid, strict=True) if t >= start]
    return sum(1 for g in vals if abs(g - target) <= band) / max(1, len(vals))


def time_to_settle(trace: Trace, after: float, target: float, band: float, hold: float = 3.0) -> float | None:
    """Seconds after ``after`` until the grid stays within the band for ``hold`` s."""
    inside_since: float | None = None
    for t, g in zip(trace.t, trace.grid, strict=True):
        if t < after:
            continue
        if abs(g - target) <= band:
            inside_since = t if inside_since is None else inside_since
            if t - inside_since >= hold:
                return inside_since - after
        else:
            inside_since = None
    return None


def energy_wh(trace: Trace, sign: int, start: float = 0.0, end: float = 1e18) -> float:
    """Grid import (sign +1) or export (sign −1) energy in Wh."""
    dt = trace.t[1] - trace.t[0] if len(trace.t) > 1 else 0.1
    return sum(max(sign * g, 0.0) for t, g in zip(trace.t, trace.grid, strict=True) if start <= t < end) * dt / 3600


def writes(sim: Simulation) -> int:
    return sum(len(s.writes) for s in sim.sets)
