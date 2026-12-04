"""Small power in shadow mode: the measurement with one button, and the passive count.

OPDRACHT-meting-klein-vermogen (W9). The series of ``core.small_power.STEPS`` replaces seven
separate ``zephyr.test_command`` calls: RAM writes only, 0 W between the steps and one standby
(flash) at the end. The mode is set to Standby for the run and put back afterwards, also after a
restart in the middle. The passive count reads every report, whoever wrote the limits.
"""

from __future__ import annotations

import asyncio
import time
from collections import deque
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, LOGGER
from .core.engine import Mode, ReasonCode
from .core.small_power import KEEP_DAYS, PAUSE_S, STEPS, PassiveBands, SetCheck, abort_reason, preflight, proposal
from .core.test_summary import summarize
from .core.zensdk import power_command, standby_command

if TYPE_CHECKING:
    from .control import ZephyrControl

RUNS_KEPT = 5
P1_BAD = frozenset({ReasonCode.P1_MISSING, ReasonCode.P1_LOST, ReasonCode.P1_STALE, ReasonCode.P1_TOO_SLOW})


class SmallPower:
    """The measurement (one at a time) and the passive bands per set."""

    def __init__(self, hass: HomeAssistant, control: ZephyrControl, entry_id: str) -> None:
        self.hass = hass
        self.control = control
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}.small_power")
        self.runs: deque[dict[str, Any]] = deque(maxlen=RUNS_KEPT)
        self.running: dict[str, Any] | None = None
        self.passive: dict[str, PassiveBands] = {}
        self._task: asyncio.Task[None] | None = None
        self._stop_reason: str | None = None
        # Times, adjustable in tests: a step, the pause between steps, and how often to look.
        self.steps: tuple[tuple[int, float], ...] = STEPS
        self.pause_s = PAUSE_S
        self.tick_s = 2.0

    # --- life cycle ---------------------------------------------------------------------

    async def async_setup(self) -> list[Any]:
        """Load what was kept, finish a run a restart broke off, and start counting."""
        unsubs: list[Any] = []
        data = await self._store.async_load() or {}
        for run in data.get("runs") or []:
            if isinstance(run, dict):
                self.runs.append(run)
        for key, stored in (data.get("passive") or {}).items():
            bands = PassiveBands()
            bands.restore(stored)
            self.passive[str(key)] = bands
        broken = data.get("running")
        if isinstance(broken, dict):
            self._after_restart(broken)
        for key, coordinator in self.control.runtime.coordinators.items():
            unsubs.append(coordinator.async_add_listener(self._listener(key)))
        unsubs.append(async_track_time_interval(self.hass, self._save_later, timedelta(minutes=5)))
        return unsubs

    def _after_restart(self, broken: dict[str, Any]) -> None:
        """A run was going when Home Assistant stopped: mode back, sets to 0 W, run aborted."""
        broken["status"] = "aborted"
        broken["reason"] = "restart"
        broken["finished"] = dt_util.utcnow().isoformat(timespec="seconds")
        broken.pop("previous_mode", None)
        self.runs.append(self._finished(broken))
        previous = broken.get("mode_before")
        if isinstance(previous, str) and previous in Mode._value2member_map_:
            self.control.async_set_mode(Mode(previous))
        self.hass.async_create_task(self._save(), "zephyr: save the small-power measurement")

        @callback
        def stop_sets(_now: datetime) -> None:
            self.hass.async_create_task(self._standby_all(), "zephyr: small-power measurement stopped after a restart")

        async_call_later(self.hass, 15, stop_sets)  # once the sets have reported again
        self.control._log_event("small_power_end", status="aborted", reason="restart")

    async def _save_later(self, _now: datetime | None = None) -> None:
        await self._save()

    async def _save(self) -> None:
        oldest = (dt_util.now().date() - timedelta(days=KEEP_DAYS)).isoformat()
        for bands in self.passive.values():
            bands.prune(oldest)
        running = None
        if self.running is not None:
            running = {k: v for k, v in self.running.items() if k != "reports"}
        await self._store.async_save(
            {"runs": list(self.runs), "running": running, "passive": {k: b.as_dict() for k, b in self.passive.items()}}
        )

    # --- passive ------------------------------------------------------------------------

    def _listener(self, key: str) -> Any:
        @callback
        def update() -> None:
            self._passive_update(key)

        return update

    @callback
    def _passive_update(self, key: str) -> None:
        coordinator = self.control.runtime.coordinators.get(key)
        data = coordinator.data if coordinator is not None else None
        report = data.report if data is not None and data.online else None
        if report is None:
            return
        charging = report.ac_mode is not None and int(report.ac_mode) == 1
        ac = report.grid_input_power if charging else report.output_home_power
        dc = abs(sum(p.power for p in report.packs)) if report.packs else None
        self.passive.setdefault(key, PassiveBands()).update(
            time.monotonic(),
            dt_util.now().date().isoformat(),
            None if report.ac_mode is None else int(report.ac_mode),
            int(report.input_limit),
            int(report.output_limit),
            float(ac),
            dc,
        )

    # --- the measurement ----------------------------------------------------------------

    def _p1_ok(self) -> bool:
        result = self.control.result
        return result is not None and result.grid_power is not None and result.reason.code not in P1_BAD

    def _house_w(self) -> float | None:
        result = self.control.result
        if result is None or result.grid_power is None:
            return None
        battery = 0.0
        for coordinator in self.control.runtime.coordinators.values():
            report = coordinator.data.report if coordinator.data is not None else None
            if report is not None:
                battery += report.battery_power_ac
        return result.grid_power - battery  # P1 + what the sets deliver − what they charge

    def _busy(self) -> bool:
        control = self.control
        test = control._test_task is not None and not control._test_task.done()
        return test or control.self_use is not None or (self._task is not None and not self._task.done())

    def blocked(self) -> list[dict[str, Any]]:
        """Why the measurement cannot start now (empty: it can)."""
        control = self.control
        now = time.monotonic()
        counters = control.engine.counters(now)
        checks = []
        for key, coordinator in control.runtime.coordinators.items():
            data = coordinator.data
            report = data.report if data is not None and data.online else None
            foreign = control.foreign_in_shadow.get(key)
            checks.append(
                SetCheck(
                    online=report is not None,
                    fault=bool(report is not None and report.fault),
                    soc=None if report is None else report.soc,
                    solar_w=0.0 if report is None else float(report.solar_power),
                    flash_1h=int(counters.get(key, {}).get("flash_1h", 0)),
                    foreign_age_s=None if foreign is None else now - foreign,
                )
            )
        return preflight(shadow=control.shadow, sets=checks, house_w=self._house_w(), p1_ok=self._p1_ok(), busy=self._busy())

    async def async_start(self) -> list[dict[str, Any]]:
        """Start the measurement; returns why not (empty: started)."""
        refused = self.blocked()
        if refused:
            return refused
        control = self.control
        self.running = {
            "started": dt_util.utcnow().isoformat(timespec="seconds"),
            "mode_before": control.engine.mode.value,
            "models": sorted({c.model_name for c in control.runtime.coordinators.values() if c.model_name}),
            "soc_start": [c.data.report.soc for c in control.runtime.coordinators.values() if c.data and c.data.report],
            "steps": [],
            "step": 0,
            "of": len(self.steps),
            "status": "running",
        }
        self._stop_reason = None
        control.async_set_mode(Mode.STANDBY)
        await self._save()  # a restart in the middle finds the mode to put back
        control._log_event("small_power_start")
        self._task = self.hass.async_create_background_task(self._run(), "zephyr small-power measurement")
        return []

    async def async_stop(self) -> None:
        if self._task is not None and not self._task.done():
            self._stop_reason = "user"
            self._task.cancel()
            await asyncio.wait([self._task])

    async def _send(self, watts: int, *, ac_mode: bool) -> None:
        control = self.control
        for key, writer in control.writers.items():
            data = control.runtime.coordinators[key].data
            if not control._online(key) or data is None or data.report is None:
                continue
            r = data.report
            await writer.send_now(
                power_command(watts, include_ac_mode=ac_mode, charge_max=r.charge_max_limit, deliver_max=r.inverse_max_power)
            )
            control.engine.counters_record(key, "power", time.monotonic())

    async def _standby_all(self) -> None:
        control = self.control
        for key, writer in control.writers.items():
            if control._online(key):
                await writer.send_now(standby_command())
                control.engine.counters_record(key, "test", time.monotonic())

    def _check(self, started_mono: float, house: list[float]) -> str | None:
        control = self.control
        reports = [c.data.report if c.data is not None and c.data.online else None for c in control.runtime.coordinators.values()]
        online = [r for r in reports if r is not None]
        foreign = any(at > started_mono for at in control.foreign_in_shadow.values())
        return abort_reason(
            foreign=foreign,
            p1_ok=self._p1_ok(),
            soc=[r.soc for r in online],
            fault=any(r.fault for r in online),
            online=bool(online),
            house_w=house,
        )

    def _sample(self, test: dict[str, Any], started: float, seen: dict[str, Any]) -> None:
        """Every new report of every set, as the write test records them (MEET-W9 §4)."""
        control = self.control
        t = round(time.monotonic() - started, 1)
        p1 = None if control.result is None or control.result.grid_power is None else round(control.result.grid_power)
        for key, c in control.runtime.coordinators.items():
            r = c.data.report if c.data else None
            if r is None or (r.timestamp is not None and seen.get(key) == r.timestamp):
                continue
            seen[key] = r.timestamp
            test["reports"].append(
                {
                    "t": t,
                    "set": c.number,
                    "home": round(r.output_home_power),
                    "grid_in": round(r.grid_input_power),
                    "dc": round(sum(p.power for p in r.packs)),
                    "soc": r.soc,
                    "p1": p1,
                    "smartMode": r.smart_mode,
                    "acMode": None if r.ac_mode is None else int(r.ac_mode),
                }
            )

    async def _wait(
        self, seconds: float, started_mono: float, house: list[float], test: dict[str, Any] | None, started: float
    ) -> str | None:
        """Wait ``seconds`` in ticks; record and check at every tick. Returns why to stop, or None."""
        ticks = max(1, round(seconds / self.tick_s))
        for _ in range(ticks):  # counted, not clocked: robust against clock jumps
            await asyncio.sleep(seconds / ticks)
            if test is not None:
                self._sample(test, started, test.setdefault("_seen", {}))
                house_now = self._house_w()
                if house_now is not None:
                    house.append(house_now)
            reason = self._check(started_mono, house)
            if reason is not None:
                return reason
        return None

    async def _run(self) -> None:
        assert self.running is not None
        run = self.running
        started_mono = time.monotonic()
        reason: str | None = None
        direction: int | None = None
        try:
            for index, (power, seconds) in enumerate(self.steps):
                run["step"] = index + 1
                run["asked_w"] = power
                run["step_started"] = time.monotonic()
                run["step_s"] = seconds
                test: dict[str, Any] = {"power": power, "duration": seconds, "p1_before": self._house_p1(), "reports": []}
                sign = 1 if power > 0 else -1
                await self._send(power, ac_mode=direction != sign)
                direction = sign
                self.control._log_event("small_power_step", step=index + 1, power=power)
                house: list[float] = []
                reason = await self._wait(seconds, started_mono, house, test, time.monotonic())
                run["steps"].append(summarize(test))
                if reason is not None:
                    break
                if index + 1 < len(self.steps):
                    await self._send(0, ac_mode=False)  # 0 W in RAM, no standby (OPDRACHT A.3)
                    run["asked_w"] = 0
                    reason = await self._wait(self.pause_s, started_mono, [], None, time.monotonic())
                    if reason is not None:
                        break
        except asyncio.CancelledError:
            reason = self._stop_reason or "user"
        except Exception:
            LOGGER.exception("Small-power measurement failed")
            reason = "error"
        finally:
            try:
                await self._send(0, ac_mode=False)
                await self._standby_all()  # the one flash write of the series
            except Exception:
                LOGGER.debug("Small-power measurement: stopping the sets failed", exc_info=True)
            run["status"] = "done" if reason is None else "aborted"
            if reason is not None:
                run["reason"] = reason
            run["finished"] = dt_util.utcnow().isoformat(timespec="seconds")
            previous = run.get("mode_before")
            self.runs.append(self._finished(run))
            self.running = None
            if isinstance(previous, str) and previous in Mode._value2member_map_:
                self.control.async_set_mode(Mode(previous))
            self.control._log_event("small_power_end", status=run["status"], reason=reason)
            await self._save()

    def _house_p1(self) -> int | None:
        result = self.control.result
        return None if result is None or result.grid_power is None else round(result.grid_power)

    @staticmethod
    def _finished(run: dict[str, Any]) -> dict[str, Any]:
        keep = ("started", "finished", "models", "soc_start", "status", "reason", "steps", "mode_before")
        out = {k: run[k] for k in keep if k in run}
        out["proposal"] = proposal(out.get("steps") or [])
        return out

    # --- views --------------------------------------------------------------------------

    def view(self) -> dict[str, Any]:
        running = self.running
        progress = None
        if running is not None:
            step_left = max(
                0.0, float(running.get("step_s") or 0) - (time.monotonic() - float(running.get("step_started") or time.monotonic()))
            )
            later = sum(s for _, s in self.steps[int(running.get("step") or 1) :]) + self.pause_s * max(
                0, len(self.steps) - int(running.get("step") or 1)
            )
            reached = 0.0
            for coordinator in self.control.runtime.coordinators.values():
                r = coordinator.data.report if coordinator.data else None
                if r is not None:
                    reached += r.grid_input_power if (running.get("asked_w") or 0) > 0 else r.output_home_power
            progress = {
                "step": running.get("step"),
                "of": running.get("of"),
                "asked_w": running.get("asked_w"),
                "reached_w": round(reached),
                "left_s": round(step_left + later),
                "steps": running.get("steps"),
            }
        return {
            "shadow": self.control.shadow,
            "blocked": self.blocked() if running is None else [],
            "running": progress,
            "runs": list(self.runs),
            "series": [{"power": p, "seconds": s} for p, s in self.steps],
        }

    def passive_view(self, key: str) -> dict[str, Any]:
        bands = self.passive.get(key)
        return {} if bands is None else bands.view()

    def diagnostics(self) -> dict[str, Any]:
        return {"runs": list(self.runs), "running": self.view()["running"]}
