"""Settings with defaults and validation (SPEC-basis §11).

Every setting has a default, so ZEPHYR works without filling anything in.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
from typing import Any


class SettingsError(ValueError):
    """A setting is outside its allowed range."""


@dataclass(frozen=True, slots=True)
class Settings:
    # Battery limits
    min_soc: float = 10.0
    """%, 5–50."""
    max_soc: float = 100.0
    """%, 70–100."""
    max_charge_power: int | None = None
    """W for all sets together (the controller, the distributor and the planner); None: the sum of
    what the sets report. Each set keeps its own reported maximum (OPDRACHT-max-vermogen-en-netgrens A)."""
    """W; None = device limit."""
    max_deliver_power: int | None = None
    main_fuse: float = 35.0
    """A per phase of the main fuse (OPDRACHT-max-vermogen-en-netgrens B): the grid guard keeps the
    current per phase below ``main_fuse × fuse_margin`` while charging from the grid."""
    fuse_margin: float = 90.0
    """% of the fuse the grid guard allows."""
    max_grid_import: int | None = None
    """W of grid import the grid guard allows while charging from the grid (B25); None: no limit."""
    swap_kwh: float = 0.4
    """Several sets: a waiting set takes over when it holds this much more (delivering) or less
    (charging) than the worst active one, and at least ``SWAP_SOC`` points (OPDRACHT-verdeler-opties §2)."""
    all_sets_active: bool = False
    """Several sets: every set works as soon as each gets at least ``min_power`` (OPDRACHT-verdeler-opties §4)."""
    equal_power: bool = False
    """Several sets: the same power for each working set instead of by capacity and SOC."""
    preferred_set: int | None = None
    """Several sets: the number of the set that works first, in both directions (OPDRACHT-verdeler-voorkeursset)."""
    group_fuse: float | None = None
    """A of the circuit the sets share (e.g. B16): their total power stays within
    ``group_fuse × 230 V × fuse_margin``, both directions; None: no limit."""
    """W; None = device limit."""
    standby_after: float = 300.0
    """s without a setpoint before a set goes to standby."""
    recharge_below_min_power: int = 300
    """W used to recharge when the SOC dropped below the minimum."""

    # Controller (advanced)
    target_grid_deliver: float = 5.0
    """W on the grid while delivering (+ = import)."""
    target_grid_charge: float = -30.0
    """W on the grid while charging from solar surplus (− = export)."""
    gain_import: float = 1.0
    gain_export: float = 1.0
    """Share of the grid error corrected per step. 1.0 because the controller
    waits until the set has settled (simulation, M3); SPEC-basis started at 0.7/0.9."""
    deadband: float = 25.0
    min_power: int = 100
    """W; smaller setpoints become 0. Delivering; charging uses ``min_power_charge`` when set
    (MEET-W9 §7: per model and per direction)."""
    min_power_charge: int | None = None
    """W for charging; None = ``min_power``."""
    min_power_restart_margin: int = 0
    """MEET-W9 §7.1.3: from 0 W the battery starts only when the demand is this much above the
    minimum (two meter readings); it stops below the minimum. Spares the relay."""
    switch_threshold: float = 50.0
    """W the new direction must exceed ..."""
    switch_delay: float = 10.0
    """... for this many seconds before charging and delivering swap."""
    reverse_min_power: int = 250
    """W the opposite direction needs before a recently active set swaps (0 = off). Below it the
    set idles at 0 W: a short load while charging from solar stops the charging, but does not
    flip the set to delivering ~150 W for half a minute (two relay switches for ~1 Wh)."""
    solar_start_power: int = 250
    """W of solar surplus, averaged over ``solar_start_window``, before charging from solar starts
    (OPDRACHT-zonneladen §1.2.1): 100-200 W on a cloudy day started and stopped the set every
    few minutes (41 relay switches a day) for ~100 Wh at a poor efficiency."""
    solar_start_window: float = 30.0
    solar_stop_delay: float = 30.0
    """s of import (> 50 W) before charging from solar stops; a shorter dip lowers it to ``min_power``."""
    solar_min_on: float = 300.0
    """s charging from solar stays on after a start (at least ``min_power``), unless full or the mode/plan changes."""
    reverse_window: float = 120.0
    """s after the last non-zero setpoint during which ``reverse_min_power`` applies. After that
    the set counts as idle and the normal ``min_power`` holds again (evening: delivering after charging)."""
    flash_limit_hour: int = 10
    """Flash writes (standby, SOC limits) per set in the last hour above which flash is paused (PLAN-M4b §2.7)."""
    flash_limit_day: int = 50
    """The same over 24 hours."""
    min_command_step: int = 30
    """W a new power command must differ from the last one sent. Smaller changes (10-20 W steps
    on meter noise) are not written; the 60 s refresh still sends the latest setpoint."""
    min_step_interval: float = 2.0
    """s between controller steps."""
    ramp_up_rate: float = 330.0
    """W/s the set needs to ramp up (measured)."""
    min_settle: float = 3.0
    startup_time: float = 2.5
    """s a set needs to start from 0 W / standby. Live on a 2400 Pro (25-11) 9-11 s passed from the
    command to the first report with power when the relay was open; live control therefore waits
    for the measurement (``reach_timeout``). The twin still uses this value (to calibrate)."""
    report_lag: float = 1.5
    reach_timeout: float = 15.0
    after_reach: float = 2.0
    """s live control waits after the set reached a command, so P1 and the report agree."""
    """s after a command during which live control waits for the set to reach it (measured)."""
    """s the report lags behind the set."""
    deviation_limit: float = 200.0
    """W between command and measurement that counts as "set cannot follow" ..."""
    deviation_time: float = 15.0
    """... when it lasts this many seconds."""

    # Shadow mode
    twin_delay: float = 1.5
    """s the virtual grid of the twin lags (core/twin.py). The real set's power is known from a
    report 1-3 s old; P1 and the twin are taken this much earlier to match it. Simulation with
    another controller driving the set: 0 s gave 166-303 writes against 98 live, 1.5 s 86-110."""

    # P1 meter
    p1_stale_after: float = 10.0
    """s without a P1 report before the setpoint goes to 0 (at least 2.5 meter intervals)."""
    p1_balanced_silence: float = 30.0
    """s without a P1 report before 0 W while the last value was balanced (within the dead zone)."""
    p1_probe_step: int = 30
    """W (OPDRACHT-p1-stil-in-balans): a silent meter in balance gets a step this size before 0 W."""
    p1_probe_timeout: float = 10.0
    """s the probe waits for the meter to answer before ``p1_stale``."""
    p1_lost_after: float = 60.0
    """s without a P1 report before the sets go to standby (at least 6 meter intervals)."""
    slow_p1_interval: float = 2.5
    """Above this mean interval (s) the meter counts as slow."""
    too_slow_p1_interval: float = 25.0
    """Above this interval (s) zero-meter control stops. DSMR 4 meters send every 10 s."""
    slow_gain: float = 1.0
    """The controller waits for a new P1 value after the set has settled, so full correction is safe."""
    slow_deadband: float = 50.0
    slow_export_band: float = 20.0
    """W; slow profile while delivering: the dead zone stops at this much export (−20…+55 W
    with the delivering target of 5 W), so a 10 s meter does not sit on export for minutes
    (OPDRACHT-p1-profiel §7.4). The medium profile has −20…+30 W already (``deadband``)."""

    # Blocks
    discharge_block_delay: float = 10.0

    # P1 filters (core/grid_filter.py)
    step_threshold: float = 800.0
    """W; a sudden rise above this is held back (0 = off). Short peaks such as a boiling-water tap."""
    step_hold: float = 10.0
    """s; a rise that lasts longer is followed."""
    step_window: float = 2.5
    """s; a rise is measured from the lowest value in this window (a rise can span two samples)."""
    noise_band: float = 75.0
    """W; deviations from the recent mean within this band are smoothed (0 = off)."""
    noise_window: float = 3.0
    """s over which the mean is taken."""

    def min_for(self, direction: float) -> int:
        """The minimum power for a direction: + charging, − (or 0) delivering."""
        if direction > 0 and self.min_power_charge is not None:
            return self.min_power_charge
        return self.min_power

    def validated(self) -> Settings:
        """Return self when every value is in range; raise otherwise."""
        checks: dict[str, tuple[float, float]] = {
            "min_soc": (5, 50),
            "max_soc": (70, 100),
            "standby_after": (30, 3600),
            "recharge_below_min_power": (50, 2400),
            "target_grid_deliver": (-200, 200),
            "target_grid_charge": (-500, 100),
            "gain_import": (0.1, 1.0),
            "gain_export": (0.1, 1.0),
            "deadband": (0, 300),
            "min_power": (0, 500),
            "min_power_restart_margin": (0, 200),
            "switch_threshold": (0, 500),
            "switch_delay": (0, 120),
            "reverse_min_power": (0, 1000),
            "reverse_window": (0, 3600),
            "solar_start_power": (0, 2400),
            "solar_start_window": (0, 600),
            "solar_stop_delay": (0, 600),
            "solar_min_on": (0, 3600),
            "min_command_step": (10, 200),
            "flash_limit_hour": (1, 100),
            "flash_limit_day": (1, 1000),
            "min_step_interval": (0.5, 30),
            "step_threshold": (0, 5000),
            "step_hold": (0, 60),
            "step_window": (0, 10),
            "noise_band": (0, 300),
            "noise_window": (0, 30),
            "twin_delay": (0, 5),
            "reach_timeout": (0, 60),
            "after_reach": (0, 10),
        }
        for name, (lo, hi) in checks.items():
            value = getattr(self, name)
            if not lo <= value <= hi:
                raise SettingsError(f"{name}={value} outside {lo}–{hi}")
        if not 6 <= self.main_fuse <= 100:
            raise SettingsError(f"main_fuse={self.main_fuse} outside 6–100")
        if not 50 <= self.fuse_margin <= 100:
            raise SettingsError(f"fuse_margin={self.fuse_margin} outside 50–100")
        if self.preferred_set is not None and self.preferred_set < 1:
            raise SettingsError(f"preferred_set={self.preferred_set} is no set number")
        if not 0 <= self.swap_kwh <= 5:
            raise SettingsError(f"swap_kwh={self.swap_kwh} outside 0–5")
        if self.group_fuse is not None and not 6 <= self.group_fuse <= 63:
            raise SettingsError(f"group_fuse={self.group_fuse} outside 6–63")
        if self.max_grid_import is not None and not 1000 <= self.max_grid_import <= 50000:
            raise SettingsError(f"max_grid_import={self.max_grid_import} outside 1000–50000")
        for name in ("max_charge_power", "max_deliver_power"):
            value = getattr(self, name)
            if value is not None and not 0 <= value <= 10000:
                raise SettingsError(f"{name}={value} outside 0–10000")
        if self.min_soc >= self.max_soc:
            raise SettingsError("min_soc must be below max_soc")
        return self

    def with_changes(self, **changes: Any) -> Settings:
        known = {f.name for f in fields(self)}
        unknown = set(changes) - known
        if unknown:
            raise SettingsError(f"unknown settings: {sorted(unknown)}")
        return replace(self, **changes).validated()
