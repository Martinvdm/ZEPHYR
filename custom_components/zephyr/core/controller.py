"""Zero-meter controller (SPEC-basis §5).

Computes the total battery setpoint P_doel (+ charging, − delivering) from
the grid meter and the battery's current power. It is a position-form
controller: every step starts from what the battery does now, so there is
no integrator that can wind up, and it recovers at once after a restart.

Within the settling time after a command the last command counts as the
battery power (the report lags behind), so the same error is not
corrected twice (TOETS-specificaties).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import StrEnum

from .settings import Settings

ADOPTED_IMPORT_W = 50.0
"""W of import (or export) on the meter that decides what a taken-over charge is (§2)."""


class Direction(StrEnum):
    NONE = "none"
    CHARGE = "charge"
    DELIVER = "deliver"


@dataclass(frozen=True, slots=True)
class ControllerInput:
    now: float
    grid_power: float
    """P_net,corr in W (+ import)."""
    battery_power: float
    """Measured AC battery power in W (+ charging)."""
    max_charge: float
    """W the battery may charge now (0 = not allowed)."""
    max_deliver: float
    """W the battery may deliver now (0 = not allowed)."""
    p1_interval: float
    """Mean interval of the P1 meter in s."""
    sample: int | None = None
    """Number of the P1 sample; the controller decides once per sample (None: every step)."""
    no_export: bool = False
    """The export price is negative: the delivering target stays ≥ 0 W (SPEC-basis §9), also when
    the user chose a negative one (OPDRACHT-doel-net-instelbaar §3.5)."""


@dataclass(frozen=True, slots=True)
class ControllerOutput:
    setpoint: int
    """W, + charging, − delivering, rounded to 10 W."""
    demand: float
    """Full correction (gain 1), before limits: what the house asks of the battery."""
    regulated: bool
    """False when this step changed nothing (too soon, settling, dead zone)."""
    waiting_for_direction: bool
    """True while a change of direction is held back."""


def _sign_direction(value: float, threshold: float) -> Direction:
    if value > threshold:
        return Direction.CHARGE
    if value < -threshold:
        return Direction.DELIVER
    return Direction.NONE


def _round10(value: float) -> int:
    return int(round(value / 10.0) * 10)


class ZeroMeterController:
    """Stateful zero-meter controller for the total of all sets."""

    def __init__(self, settings: Settings, *, trust_commands: bool = True) -> None:
        self.settings = settings
        self.trust_commands = trust_commands
        self.extra_settle = 0.0
        self.startup_time: float | None = None
        """Start time of the sets' model (s), set in shadow mode; None = ``settings.startup_time``."""
        """s added to the settling time (shadow mode with the twin: the virtual grid lags)."""
        self.followed_battery = False
        self.wait_for_reach = False
        self._reached_at: float | None = None
        """Live control from the measurement: settle until the set reached the command."""
        """Shadow mode: the last step took over the measured battery power (no write needed)."""
        """False in shadow mode: commands are not carried out."""
        self.setpoint = 0
        self._prev_setpoint = 0
        self._setpoint_at = -1e9
        self._last_step = -1e9
        self._error_at_command = 0.0
        self._last_direction = Direction.NONE
        self._pending: Direction = Direction.NONE
        self._pending_since: float | None = None
        self._start_count = 0
        self._deviation_since: float | None = None
        self._last_sample: int | None = None
        self._last_demand = 0.0
        self._active_at = -1e9
        """Last time the setpoint was not 0 (for ``reverse_window``)."""
        self._surplus: deque[tuple[float, float]] = deque()
        """(time, charge demand) while idle: the start needs a lasting surplus (OPDRACHT-zonneladen §1.2.1)."""
        self._charge_on_at = -1e9
        self._import_since: float | None = None
        self.solar_waiting: float | None = None
        """Mean solar surplus (W) while a start from solar is held back; None otherwise."""
        self._adopted_charge = False
        """Charging taken over when going live, not started by ZEPHYR (OPDRACHT-herstart-standby §2)."""

    @property
    def charging_side(self) -> bool:
        """The last direction was charging (also while the setpoint is 0 on the way to delivering)."""
        return self._last_direction is Direction.CHARGE

    def take_over(self, power: float, now: float) -> None:
        """Continue from what the set does now (going live, B35): no step to 0 W."""
        self.reset(now)
        follow = round(power / 10) * 10
        if abs(follow) < self.settings.min_for(follow):
            follow = 0
        self.setpoint = follow
        self._prev_setpoint = follow
        self._setpoint_at = -1e9  # nothing to settle: the set already runs at this power
        if follow:
            self._last_direction = Direction.CHARGE if follow > 0 else Direction.DELIVER
            self._active_at = now
        # §2: charging that was running is no solar session of ZEPHYR's own (no minimum on-time,
        # no stop delay); with import on the meter it is not solar charging at all.
        self._adopted_charge = follow > 0

    def hold(self, power: int, now: float) -> None:
        """A fixed setpoint chosen outside the controller (pulsing load): continue from it later."""
        if power == self.setpoint:
            return
        self._prev_setpoint, self.setpoint = self.setpoint, power
        self._setpoint_at = self._last_step = now
        self._pending, self._pending_since, self._start_count = Direction.NONE, None, 0
        if power:
            self._last_direction = Direction.CHARGE if power > 0 else Direction.DELIVER
            self._active_at = now

    def reset(self, now: float) -> None:
        """Start from zero (mode change, restart, safety stop)."""
        self.setpoint = 0
        self._prev_setpoint = 0
        self._setpoint_at = now
        self._pending = Direction.NONE
        self._pending_since = None
        self._start_count = 0
        self._deviation_since = None
        self._last_demand = 0.0
        self._active_at = -1e9
        self._surplus.clear()
        self._charge_on_at = -1e9
        self._import_since = None
        self.solar_waiting = None
        self._adopted_charge = False

    # --- helpers -------------------------------------------------------

    def _settle_time(self, p1_interval: float) -> float:
        s = self.settings
        ramp = max(0.0, abs(self.setpoint) - abs(self._prev_setpoint))
        starting = self._prev_setpoint == 0 or self._prev_setpoint * self.setpoint < 0
        if self._prev_setpoint * self.setpoint < 0:
            ramp = abs(self.setpoint)
        startup = self.startup_time if self.startup_time is not None else s.startup_time
        settle = ramp / s.ramp_up_rate + s.report_lag + (startup if starting and self.setpoint != 0 else 0.0)
        # The extra lag only matters after a real change (not after a reset to 0).
        extra = self.extra_settle if self.setpoint != self._prev_setpoint else 0.0
        return max(s.min_settle, settle, p1_interval) + extra

    def _effective_battery(self, inp: ControllerInput, settling: bool) -> float:
        """The battery power the controller starts from.

        With commands that are carried out (normal operation) that is the
        last command: the report lags behind, so the measurement would make
        the controller correct the same error twice. Only when the
        measurement keeps deviating (the set cannot or will not follow) does
        the measurement count. In shadow mode nothing is carried out, so the
        measurement always counts.
        """
        s = self.settings
        if not self.trust_commands:
            return inp.battery_power
        if settling:
            self._deviation_since = None
            return float(self.setpoint)
        if abs(inp.battery_power - self.setpoint) > s.deviation_limit:
            if self._deviation_since is None:
                self._deviation_since = inp.now
            # At least two meter samples: a slow meter (DSMR 4) reports every 10 s.
            if inp.now - self._deviation_since >= max(s.deviation_time, 2 * inp.p1_interval):
                return inp.battery_power
        else:
            self._deviation_since = None
        return float(self.setpoint)

    # --- main step -----------------------------------------------------

    def step(self, inp: ControllerInput) -> ControllerOutput:
        s = self.settings
        self.followed_battery = False
        slow = inp.p1_interval > s.slow_p1_interval
        gain_import = s.slow_gain if slow else s.gain_import
        gain_export = s.slow_gain if slow else s.gain_export
        deadband = s.slow_deadband if slow else s.deadband

        if inp.now - self._last_step < s.min_step_interval:
            return self._unchanged(inp, regulated=False)
        if inp.sample is not None:
            if inp.sample == self._last_sample:
                return self._unchanged(inp, regulated=False)  # nothing new measured
            self._last_sample = inp.sample
        if self._adopted_charge:
            if self.setpoint <= 0:
                self._adopted_charge = False
            elif inp.grid_power > ADOPTED_IMPORT_W:
                # §2.2.3: charging taken over while the meter shows import (from the grid after a
                # restart): straight to 0, not down step by step as if it were solar.
                self._adopted_charge = False
                self._prev_setpoint, self.setpoint = self.setpoint, 0
                self._setpoint_at = self._last_step = inp.now
                self._import_since = None
                return ControllerOutput(setpoint=0, demand=-inp.grid_power, regulated=True, waiting_for_direction=False)
            elif inp.grid_power < -ADOPTED_IMPORT_W:
                # A surplus on the meter: it is solar charging now, counted from here (§2.2.2).
                self._adopted_charge = False
                self._charge_on_at = inp.now

        settling = inp.now - self._setpoint_at < self._settle_time(inp.p1_interval)
        if not settling and self.wait_for_reach and inp.now - self._setpoint_at < s.reach_timeout:
            # Working from the measurement (live): wait until the set has really reached the
            # command (a start from 0 W can take ~9 s, relay), and then a little longer so P1
            # shows the same state as the report. The report lags 0-3 s, varying; computing
            # while one of them still showed the old state over- or undershot (seen live 25-11).
            gap = abs(inp.battery_power - self.setpoint)
            if gap > max(60.0, 0.15 * abs(self.setpoint)):
                self._reached_at = None
                settling = True
            elif self._reached_at is None or self._reached_at < self._setpoint_at:
                self._reached_at = inp.now
                settling = True
            elif inp.now - self._reached_at < s.after_reach:
                settling = True
        battery = self._effective_battery(inp, settling)
        if self.setpoint == 0 and self.wait_for_reach:
            # Live and idle by our own command: start from the P1 alone. The report can lag
            # well behind (seen 28-11: 169 W for up to 37 s after 0 W, while P1 had already
            # dropped 165 W); with that value a surplus of 50 W became a start at 170 W, an
            # import, a stop and a new start, 15 times in an hour.
            battery = 0.0

        # Target on the grid depends on whether we would charge or deliver.
        deliver_target = max(0.0, s.target_grid_deliver) if inp.no_export else s.target_grid_deliver
        target = deliver_target
        demand = battery - (inp.grid_power - target)
        if demand > 0:
            target = s.target_grid_charge
            demand = battery - (inp.grid_power - target)
        error = inp.grid_power - target

        if settling:
            # Only react during settling when things got clearly worse (export or a new jump).
            worse = abs(error) > abs(self._error_at_command) + 300 or (error < -100 and self.setpoint <= 0)
            if not worse:
                self._last_demand = demand
            return self._unchanged(inp, regulated=False, demand=demand)

        low = -deadband
        if slow and target == deliver_target:
            # A slow meter lets at most ``slow_export_band`` W go out while idle; with a delivering
            # target of that size or more the meter is meant to stay on the import side: not below 0 W.
            floor = -s.slow_export_band if target < s.slow_export_band else 0.0
            low = max(low, floor - target)
        if low < error < deadband and self._pending is Direction.NONE:
            self._last_step = inp.now
            self._last_demand = demand
            if not self.trust_commands:
                self._follow_battery(battery, inp.now)
            return self._unchanged(inp, regulated=False, demand=demand)

        gain = gain_import if error > 0 else gain_export
        raw = battery - gain * error
        raw = min(raw, inp.max_charge) if raw > 0 else max(raw, -inp.max_deliver)
        demand_limited = min(demand, inp.max_charge) if demand > 0 else max(demand, -inp.max_deliver)

        # Minimum power with start hysteresis: start only after two samples above it.
        wanted = _sign_direction(demand_limited, s.switch_threshold)
        least = s.min_for(demand_limited)
        # MEET-W9 §7.1.3: from 0 W a start needs the minimum plus the restart margin; running, the
        # set stops below the minimum (80 % of it, as before).
        small = abs(demand_limited) < least + (s.min_power_restart_margin if self.setpoint == 0 else 0)
        if small and (abs(demand_limited) < 0.8 * least or self.setpoint == 0):
            raw = 0.0
            wanted = Direction.NONE

        # A recently active set only swaps direction for a real demand. A short load while
        # charging from solar asks ~100-200 W of delivering once the charging stopped; idling
        # at 0 W costs a few Wh of import, swapping costs two relay switches and the way back.
        recently_active = inp.now - self._active_at < s.reverse_window
        if (
            s.reverse_min_power > 0
            and recently_active
            and wanted is not Direction.NONE
            and self._last_direction is not Direction.NONE
            and wanted is not self._last_direction
            and abs(demand_limited) < s.reverse_min_power
        ):
            raw = 0.0
            wanted = Direction.NONE

        # Charging from solar starts only on a lasting surplus (§1.2.1): the mean over the window
        # must reach solar_start_power. A cloudy day's 100-200 W no longer starts and stops the set.
        self.solar_waiting = None
        # Not when the set already charges (another controller started it, shadow): that is no start.
        if self.setpoint == 0 and wanted is Direction.CHARGE and s.solar_start_power > 0 and battery < s.min_for(1):
            self._surplus.append((inp.now, demand_limited))
            while self._surplus and inp.now - self._surplus[0][0] > s.solar_start_window:
                self._surplus.popleft()
            mean = sum(d for _, d in self._surplus) / len(self._surplus)
            span = inp.now - self._surplus[0][0]
            if span < s.solar_start_window - max(inp.p1_interval, 1.0) or mean < s.solar_start_power:
                self.solar_waiting = mean
                raw = 0.0
                wanted = Direction.NONE
        elif self.setpoint == 0:
            self._surplus.clear()

        if small or wanted is Direction.NONE:
            self._start_count = 0
        elif self.setpoint == 0:
            self._start_count += 1
        else:
            self._start_count = 0
        # The start hysteresis must not clear a pending change of direction: that restarted
        # switch_delay one sample later (seen: 16 s instead of 10 s from charging to delivering).
        start_hold = self.setpoint == 0 and wanted is not Direction.NONE and self._start_count < 2

        # Change of direction only after it persisted (SPEC-basis §5.4).
        waiting = False
        if wanted is not Direction.NONE and self._last_direction is not Direction.NONE and wanted is not self._last_direction:
            if self._pending is not wanted:
                self._pending = wanted
                self._pending_since = inp.now
            assert self._pending_since is not None
            if inp.now - self._pending_since < s.switch_delay:
                raw = 0.0
                waiting = True
            else:
                self._pending = Direction.NONE
                self._pending_since = None
        elif wanted is self._last_direction or wanted is Direction.NONE:
            self._pending = Direction.NONE
            self._pending_since = None

        if start_hold:
            raw = 0.0
        elif self.setpoint == 0 and wanted is not Direction.NONE and not waiting:
            raw = max(abs(raw), s.min_for(raw)) * (1 if raw > 0 else -1)

        new = _round10(raw)
        if 0 < abs(new) < s.min_for(new):
            # Hysteresis: an active set stays at the minimum while demand ≥ 80 % of it.
            keep = self.setpoint != 0 and abs(demand_limited) >= 0.8 * s.min_for(new)
            new = s.min_for(new) * (1 if new > 0 else -1) if keep else 0
        new = self._hold_solar_charge(inp, new, demand_limited)
        self._last_step = inp.now
        if new != self.setpoint:
            self._prev_setpoint = self.setpoint
            self.setpoint = new
            self._setpoint_at = inp.now
            self._error_at_command = error
        if new > 0:
            self._last_direction = Direction.CHARGE
        elif new < 0:
            self._last_direction = Direction.DELIVER
        if new != 0:
            self._active_at = inp.now
        if new > 0 and self._prev_setpoint <= 0 and self.setpoint == new and self._setpoint_at == inp.now:
            self._charge_on_at = inp.now
        self._last_demand = demand
        return ControllerOutput(setpoint=self.setpoint, demand=demand, regulated=True, waiting_for_direction=waiting)

    def _hold_solar_charge(self, inp: ControllerInput, new: int, demand_limited: float) -> int:
        """Charging from solar stops only after a lasting import (§1.2.2) and not within the minimum
        on-time (§1.2.3); until then it stays at ``min_power``. Not for a real load that asks the
        battery to deliver (≥ ``reverse_min_power``), and not when the set may not charge (full)."""
        s = self.settings
        if self.setpoint <= 0 or new > 0 or self._adopted_charge:
            self._import_since = None
            return new
        if inp.max_charge < s.min_for(1) or demand_limited <= -max(s.reverse_min_power, s.min_for(-1)):
            self._import_since = None
            return new
        importing = inp.grid_power > 50  # import from the meter itself, not against the target
        if importing:
            self._import_since = self._import_since if self._import_since is not None else inp.now
        else:
            self._import_since = None
        within_min_on = inp.now - self._charge_on_at < s.solar_min_on
        long_import = self._import_since is not None and inp.now - self._import_since >= s.solar_stop_delay
        if within_min_on or not long_import:
            return s.min_for(1)
        self._import_since = None
        return new

    def _follow_battery(self, battery: float, now: float) -> None:
        """Shadow mode, grid in balance: the set already does the right thing (decided by another
        system), so that is what ZEPHYR would ask too. Without this the setpoint of an earlier
        step stayed visible (seen: -410 W while the set delivered 150 W with the grid at +25 W)."""
        follow = round(battery / 10) * 10
        if abs(follow) < self.settings.min_for(follow):
            follow = 0
        if follow != 0:
            self._active_at = now
        self.followed_battery = follow != self.setpoint
        if self.followed_battery:
            self._prev_setpoint = self.setpoint
            self.setpoint = follow
            self._last_direction = Direction.CHARGE if follow > 0 else Direction.DELIVER if follow < 0 else self._last_direction

    def _unchanged(self, inp: ControllerInput, *, regulated: bool, demand: float | None = None) -> ControllerOutput:
        # Limits may have changed (full/empty/blocked): respect them immediately.
        limited = self.setpoint
        if limited > inp.max_charge:
            limited = int(inp.max_charge) // 10 * 10
        if limited < -inp.max_deliver:
            limited = -(int(inp.max_deliver) // 10 * 10)
        if 0 < abs(limited) < self.settings.min_for(limited):
            limited = 0
        if limited != self.setpoint:
            self._prev_setpoint = self.setpoint
            self.setpoint = limited
            self._setpoint_at = inp.now
        if self.setpoint != 0:
            self._active_at = inp.now
        return ControllerOutput(
            setpoint=self.setpoint,
            # Without a new evaluation the last known demand still holds (keeps the reason steady).
            demand=demand if demand is not None else self._last_demand,
            regulated=regulated,
            waiting_for_direction=self._pending is not Direction.NONE,
        )
