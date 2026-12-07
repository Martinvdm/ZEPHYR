"""Shadow data per set kept over a reload and a restart (OPDRACHT-M7b-overname-historie §2).

Testers update often; each update restarted the 24 h of per-set history, the events, the
offline episodes and the grid rows. Now they are saved every 15 minutes and at unload, and
read back at the start. A restart of Home Assistant (an update) does not unload the entry, so
a delayed save is always pending: HA writes it, with a fresh snapshot, when it stops (diagnosis
A tester, 1-12: up to 15 minutes were lost). Times that are monotonic in memory are stored as wall-clock times.
Rows older than 24 hours are dropped. Kept in Home Assistant's storage only (never in the
diagnostics as such: those show the data without entity ids or serial numbers).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, LOGGER

if TYPE_CHECKING:
    from . import ZephyrRuntime

SAVE_EVERY: Final = timedelta(minutes=15)
KEEP_S: Final = 24 * 3600
VERSION: Final = 1


def _to_wall(mono: float | None, now_mono: float, now_wall: float) -> float | None:
    return None if mono is None else now_wall - (now_mono - mono)


def _to_mono(wall: float | None, now_mono: float, now_wall: float) -> float | None:
    return None if wall is None else now_mono - (now_wall - wall)


GRID_KEY = "\0grid"


def _recent_all(data: dict[str, Any], now: datetime) -> dict[str, list[list[Any]]]:
    """The recent history rows per set, and of the grid (``GRID_KEY``)."""
    out = {key: _recent_rows(saved.get("history") or [], now) for key, saved in (data.get("sets") or {}).items()}
    out[GRID_KEY] = _recent_rows((data.get("grid") or {}).get("rows") or [], now)
    return out


def _recent_rows(rows: list[list[Any]], now: datetime) -> list[list[Any]]:
    out = []
    for row in rows:
        try:
            at = datetime.fromisoformat(str(row[0]))
        except (ValueError, IndexError):
            continue
        if (now - at).total_seconds() <= KEEP_S:
            out.append(row)
    return out


class ShadowStore:
    def __init__(self, hass: HomeAssistant, entry_id: str, runtime: ZephyrRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self._store: Store[dict[str, Any]] = Store(hass, VERSION, f"{DOMAIN}.{entry_id}.shadow_data")
        self.restored = False
        """The file was read. Before that nothing is saved or armed: HA's Store hands a pending write
        back to ``async_load``, and at a busy start-up the read waits for a free slot while
        ``async_start`` already armed the save. The read then got the empty data of the new start
        and the next save overwrote the file: the history lasted only since the last restart
        (0.8.270 – 0.8.352, OPDRACHT-restart-rewrite-en-historie §2.2)."""
        self.status: dict[str, Any] = {}
        """For the diagnosis: what the last restore read and when the last save was."""

    def snapshot(self) -> dict[str, Any]:
        now_mono, now_wall = time.monotonic(), time.time()
        sets: dict[str, Any] = {}
        for key, c in self.runtime.coordinators.items():
            sets[key] = {
                "history": [list(r) for r in c.history],
                "events": [[_to_wall(at, now_mono, now_wall), kind, details] for at, kind, details in c.events],
                "episodes": [[_to_wall(s, now_mono, now_wall), _to_wall(e, now_mono, now_wall)] for s, e in c.health.episodes],
                "max_limits": None if c.max_limits is None else list(c.max_limits),
                "limit_changed_at": c.limit_changed_at,
                "limit_previous": c.limit_previous,
                "temp_days": dict(c.temp_days),
            }
        data: dict[str, Any] = {"saved_at": now_wall, "sets": sets}
        control = self.runtime.control
        if control is not None:
            twin = control.engine.twin_export()
            if twin is not None:
                data["twin"] = twin  # OPDRACHT-tweeling-drift-dagtotalen §B
            grid = control.grid_history
            data["grid"] = {"rows": [list(r) for r in grid.rows], "phases": grid.phases}
            data["phase_suggest"] = control.phase_suggest.as_dict()
            d = control.engine.distributor
            data["distributor"] = {
                "counts": dict(d.counts),
                "transition_wh": d.transition_wh,
                "sets": {
                    k: {
                        "start_times": list(s.start_times),
                        "cold_times": list(s.cold_times),
                        "warm_times": list(s.warm_times),
                        "failed": s.failed,
                    }
                    for k, s in d._states.items()
                },
                "would_swap": [{**w, "at": _to_wall(w["at"], now_mono, now_wall)} for w in d.would_swap],
            }
        return data

    def _safe_snapshot(self) -> dict[str, Any]:
        try:
            return self.snapshot()
        except Exception as err:  # never let saving shadow data break anything
            LOGGER.debug("Shadow data snapshot failed: %s", err)
            return {"saved_at": time.time(), "sets": {}}

    @callback
    def _arm(self) -> None:
        """A save that waits until the next interval, or until HA stops (final write)."""
        if self.restored:
            self._store.async_delay_save(self._safe_snapshot, SAVE_EVERY.total_seconds())

    async def async_save(self, _now: datetime | None = None) -> None:
        if not self.restored:
            return  # the file was not read yet: saving now would replace it with a fresh start
        try:
            await self._store.async_save(self.snapshot())
            self.status["saved_at"] = dt_util.utcnow().isoformat(timespec="seconds")
        except Exception as err:  # never let saving shadow data break anything
            LOGGER.warning("Shadow data not saved: %s", err)
            self.status["save_error"] = str(err)
        self._arm()  # async_save cancels a pending delayed save: arm it again

    async def async_restore(self, distributor_too: bool = True) -> None:
        """Read the saved data back into empty structures (a handed-over engine keeps its own distributor)."""
        try:
            await self._restore(distributor_too)
        finally:
            self.restored = True
            self._arm()

    async def _restore(self, distributor_too: bool) -> None:
        try:
            data = await self._store.async_load() or {}
        except Exception as err:
            LOGGER.warning("Stored shadow data ignored: %s", err)
            self.status["restore_error"] = str(err)
            return
        saved_at = data.get("saved_at")
        self.status["restored_at"] = dt_util.utcnow().isoformat(timespec="seconds")
        self.status["file_saved_at"] = (
            dt_util.utc_from_timestamp(saved_at).isoformat(timespec="seconds") if isinstance(saved_at, int | float) else None
        )
        now = dt_util.utcnow()
        # Filtering thousands of rows: not on the event loop.
        recent = await self.hass.async_add_executor_job(_recent_all, data, now)
        now_mono, now_wall = time.monotonic(), time.time()
        oldest = now_wall - KEEP_S
        for key, saved in (data.get("sets") or {}).items():
            c = self.runtime.coordinators.get(key)
            if c is None:
                continue
            rows = recent.get(key, [])
            self.status.setdefault("rows", {})[str(c.number)] = len(rows)
            c.restore_temp_days(saved.get("temp_days"))
            if rows and not c.history:
                c.history.extend(rows)
            elif rows:
                kept = list(c.history)
                c.history.clear()
                c.history.extend(rows + kept)
            events = [e for e in saved.get("events") or [] if isinstance(e, list) and len(e) == 3 and (e[0] or 0) >= oldest]
            restored = [[_to_mono(at, now_mono, now_wall), kind, details] for at, kind, details in events]
            current = list(c.events)
            c.events.clear()
            c.events.extend(restored + current)
            episodes = [
                [_to_mono(s, now_mono, now_wall), _to_mono(e if e is not None else data.get("saved_at"), now_mono, now_wall)]
                for s, e in saved.get("episodes") or []
                if s is not None and s >= oldest
            ]
            if episodes:
                c.health.episodes[:0] = episodes
            c.restore_max_limits(saved.get("max_limits"), saved.get("limit_changed_at"), saved.get("limit_previous"))
        control = self.runtime.control
        if control is None:
            return
        control.engine.twin_restore(data.get("twin"))
        if not control.phase_suggest.counts:
            control.phase_suggest.restore(data.get("phase_suggest"))
        grid = data.get("grid") or {}
        rows = recent.get(GRID_KEY, [])
        if rows:
            kept = list(control.grid_history.rows)
            control.grid_history.rows.clear()
            control.grid_history.rows.extend(rows + kept)
            control.grid_history.phases = control.grid_history.phases or bool(grid.get("phases"))
        saved = data.get("distributor")
        if distributor_too and saved:
            d = control.engine.distributor
            for name, value in (saved.get("counts") or {}).items():
                if name in d.counts and isinstance(value, int):
                    d.counts[name] += value
            d.transition_wh += float(saved.get("transition_wh") or 0.0)
            for key, s in (saved.get("sets") or {}).items():
                state = d._state(key)
                state.start_times = ([*s.get("start_times", []), *state.start_times])[-10:]
                # M7c §9: the learned start times per set survive a restart (live 4-12: 5 s default
                # after every restart while the 800 Plus took 17 s from 0 W).
                state.cold_times = ([*s.get("cold_times", []), *state.cold_times])[-10:]
                state.warm_times = ([*s.get("warm_times", []), *state.warm_times])[-10:]
                state.failed += int(s.get("failed") or 0)
            d.would_swap = [
                {**w, "at": _to_mono(w.get("at"), now_mono, now_wall)}
                for w in saved.get("would_swap") or []
                if (w.get("at") or 0) >= oldest
            ][-20:] + d.would_swap

    @callback
    def async_start(self) -> Callable[[], None]:
        self._arm()
        return async_track_time_interval(self.hass, self.async_save, SAVE_EVERY)
