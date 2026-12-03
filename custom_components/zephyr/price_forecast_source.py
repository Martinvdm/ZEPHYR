"""The price forecast in Home Assistant: jeroen.nl or DynTarNL (OPDRACHT-prijsvoorspelling-jeroen).

Reads the sensor of ha-jeroen-nl (chosen by the user; nothing is fetched from jeroen.nl by
ZEPHYR), extends the planner's horizon with it (``core/price_forecast.py``), keeps one forecast
run a day for the backtest (private: only in ZEPHYR's own storage, never in diagnostics or
exports) and works out its quality against the real prices.

DynTarNL (4-12): when its integration is installed, ZEPHYR asks its action ``dyntarnl.get_prices``
every hour and keeps one forecast run a day of it too, whichever source the planner uses. So the
two can be compared on the same days (``compare_sources``). Choosing a DynTarNL sensor as the
forecast entity makes the planner use DynTarNL's forecast.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, tzinfo
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_PRICE_FORECAST_DAYS,
    CONF_PRICE_FORECAST_ENTITY,
    CONF_PRICE_FORECAST_MODE,
    CONF_PRICE_FORECAST_VALUE,
    DOMAIN,
    LOGGER,
)
from .core.price_forecast import (
    MODE_INDICATIVE,
    MODE_OFF,
    MODES,
    VALUE_LOW,
    VALUES,
    Extension,
    Forecast,
    extend_markets,
    parse_dyntarnl,
    parse_forecast,
)

ISSUE_FORMAT: Final = "price_forecast_format"
KEEP_RUNS: Final = timedelta(days=120)
SAVE_AFTER_HOUR: Final = 6
SOURCE: Final = {"name": "jeroen.nl", "url": "https://jeroen.nl"}
DYNTARNL: Final = "dyntarnl"
DYNTARNL_SOURCE: Final = {"name": "DynTarNL", "url": "https://github.com/mvanrijnen/ha-dyntarNL"}
DYNTARNL_EVERY: Final = timedelta(hours=1)
"""DynTarNL fetches its forecasts every 6 h by default; asking every hour is cheap (its own cache)."""
COMPARE_DAYS: Final = 30


RUN_VERSION = 2
"""2: the band is bare like ``market`` (before 0.8.96 it was kept all-in, OPDRACHT-band-prijsverwachting)."""


def _repair_run(run: dict[str, Any]) -> dict[str, Any]:
    """A run kept before 0.8.96: its band was all-in and cannot be turned back (the sensor's
    line is not kept), so ``market`` stands in for it; the error per day ahead stays right."""
    if run.get("v", 1) >= RUN_VERSION:
        return run
    slots = []
    for slot in run.get("slots", []):
        start, market, low, high = slot
        slots.append([start, market, low, high] if low <= market <= high else [start, market, market, market])
    return {**run, "slots": slots, "v": RUN_VERSION}


class PriceForecastSource:
    def __init__(self, hass: HomeAssistant, entry_id: str, options: Mapping[str, Any]) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}.price_forecast")
        self.runs: list[dict[str, Any]] = []
        self._loaded = False
        self.last: Extension | None = None
        self.forecast: Forecast | None = None
        self.compare: dict[str, Any] | None = None
        self.dyntarnl: Forecast | None = None
        """The last DynTarNL forecast (None: not installed or not asked yet)."""
        self.dyntarnl_runs: list[dict[str, Any]] = []
        self.dyntarnl_error: str | None = None
        self.apply_options(options)

    def apply_options(self, options: Mapping[str, Any]) -> None:
        self.entity: str | None = options.get(CONF_PRICE_FORECAST_ENTITY) or None
        mode = options.get(CONF_PRICE_FORECAST_MODE, MODE_INDICATIVE)
        self.mode: str = mode if mode in MODES else MODE_INDICATIVE
        if not self.entity:
            self.mode = MODE_OFF
        self.days: int = int(options.get(CONF_PRICE_FORECAST_DAYS, 1))
        value = options.get(CONF_PRICE_FORECAST_VALUE, VALUE_LOW)
        self.value: str = value if value in VALUES else VALUE_LOW

    @property
    def active(self) -> bool:
        return self.mode != MODE_OFF and bool(self.entity)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.runs = [_repair_run(r) for r in data.get("runs", []) if isinstance(r, dict)]
        self.dyntarnl_runs = [r for r in data.get("dyntarnl_runs", []) if isinstance(r, dict)]
        self._loaded = True

    def async_start(self) -> Callable[[], None]:
        """Ask DynTarNL now (after the setup) and every hour; a no-op without its integration."""
        unsubs = [
            async_call_later(self.hass, 60, self._on_dyntarnl_tick),
            async_track_time_interval(self.hass, self._on_dyntarnl_tick, DYNTARNL_EVERY),
        ]

        def stop() -> None:
            for unsub in unsubs:
                unsub()

        return stop

    @callback
    def _on_dyntarnl_tick(self, _now: datetime) -> None:
        if self.hass.services.has_service(DYNTARNL, "get_prices"):
            self.hass.async_create_background_task(self.async_refresh_dyntarnl(), "zephyr: DynTarNL price forecast")

    async def async_refresh_dyntarnl(self) -> None:
        """Ask DynTarNL for its prices with the forecast; keep a run a day for the comparison."""
        response: Any = None
        for data in ({"energy": "electricity"}, {}):
            try:
                response = await self.hass.services.async_call(DYNTARNL, "get_prices", data, blocking=True, return_response=True)
                break
            except Exception as err:  # another version may take other fields
                self.dyntarnl_error = type(err).__name__
        if response is None:
            return
        self.dyntarnl_error = None
        forecast = parse_dyntarnl(response)
        self.dyntarnl = forecast
        self._keep_run(forecast, dt_util.utcnow(), self.dyntarnl_runs)

    @property
    def uses_dyntarnl(self) -> bool:
        """The chosen forecast entity is a DynTarNL sensor: the planner uses its forecast."""
        if not self.entity:
            return False
        entry = er.async_get(self.hass).async_get(self.entity)
        return (entry is not None and entry.platform == DYNTARNL) or self.entity.startswith("sensor.dyntarnl")

    def extend(self, markets: Sequence[tuple[datetime, float, bool]], now: datetime, tz: tzinfo) -> Extension | None:
        """The horizon with the forecast, or None when the source is off."""
        if not self.active or self.entity is None:
            self.last = None
            return None
        if self.uses_dyntarnl:
            forecast = self.dyntarnl or Forecast()
        else:
            state = self.hass.states.get(self.entity)
            forecast = parse_forecast(None if state is None else state.state, {} if state is None else state.attributes)
        self.forecast = forecast
        if not forecast.readable:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_FORMAT,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_FORMAT,
                translation_placeholders={"entity": self.entity},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_FORMAT)
        self.last = extend_markets(markets, forecast, now, tz, self.days, self.value)
        if not self.uses_dyntarnl:
            self._keep_run(forecast, now, self.runs)
        return self.last

    # --- runs for the backtest (§3.6) ---------------------------------------------------

    def _keep_run(self, forecast: Forecast, now: datetime, runs: list[dict[str, Any]]) -> None:
        """One run a day after 06:00 (before the day's prices are published), into ``runs``."""
        if not self._loaded or not forecast.slots or dt_util.as_local(now).hour < SAVE_AFTER_HOUR:
            return
        made = (forecast.made or forecast.slots[0].start).isoformat()
        day = dt_util.as_local(now).date().isoformat()
        if any(r.get("day") == day for r in runs):
            return  # one run a day
        runs.append(
            {
                "day": day,
                "made": made,
                "v": RUN_VERSION,
                "slots": [[s.start.isoformat(), round(s.market, 6), round(s.low, 6), round(s.high, 6)] for s in forecast.slots],
            }
        )
        oldest = (dt_util.as_local(now).date() - KEEP_RUNS).isoformat()
        runs[:] = [r for r in runs if r.get("day", "") >= oldest]
        self._store.async_delay_save(self._data, 10)
        LOGGER.debug("Price forecast: run of %s kept (%d quarters)", made, len(forecast.slots))

    def _data(self) -> dict[str, Any]:
        return {"runs": self.runs, "dyntarnl_runs": self.dyntarnl_runs}

    def quality(
        self, actual: Callable[[datetime], float | None], days: int = 30, runs: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """Per day ahead: mean absolute error (€/kWh, bare) and the share inside the band."""
        since = (dt_util.now().date() - timedelta(days=days)).isoformat()
        stats: dict[int, list[tuple[float, bool]]] = {}
        for run in self.runs if runs is None else runs:
            if run.get("day", "") < since:
                continue
            run_day = datetime.fromisoformat(run["day"]).date()
            for start, market, low, high in run.get("slots", []):
                moment = datetime.fromisoformat(start)
                real = actual(moment)
                if real is None:
                    continue
                ahead = (dt_util.as_local(moment).date() - run_day).days
                stats.setdefault(ahead, []).append((abs(market - real), low <= real <= high))
        return {
            str(ahead): {
                "quarters": len(rows),
                "mean_error": round(sum(e for e, _ in rows) / len(rows), 4),
                "inside_band": round(sum(1 for _, inside in rows if inside) / len(rows), 3),
            }
            for ahead, rows in sorted(stats.items())
        }

    def compare_sources(self, actual: Callable[[datetime], float | None], days: int = COMPARE_DAYS) -> dict[str, Any] | None:
        """Which forecast was better: jeroen.nl against DynTarNL on the quarters both forecast
        (the same run day and quarter), per day ahead. Only error figures, no forecast values
        (jeroen.nl's are private). None without runs of both."""
        if not self.runs or not self.dyntarnl_runs:
            return None
        since = (dt_util.now().date() - timedelta(days=days)).isoformat()
        theirs = {(r["day"], s[0]): s[1] for r in self.dyntarnl_runs if r.get("day", "") >= since for s in r.get("slots", [])}
        stats: dict[int, list[tuple[float, float, float, float]]] = {}
        days_seen: set[str] = set()
        for run in self.runs:
            if run.get("day", "") < since:
                continue
            run_day = datetime.fromisoformat(run["day"]).date()
            for start, market, *_ in run.get("slots", []):
                other = theirs.get((run["day"], start))
                if other is None:
                    continue
                moment = datetime.fromisoformat(start)
                real = actual(moment)
                if real is None:
                    continue
                days_seen.add(run["day"])
                ahead = (dt_util.as_local(moment).date() - run_day).days
                stats.setdefault(ahead, []).append((abs(market - real), abs(other - real), market - real, other - real))
        out: dict[str, Any] = {"days": len(days_seen), "per_day_ahead": {}}
        total_j = total_d = 0.0
        count = 0
        for ahead, rows in sorted(stats.items()):
            n = len(rows)
            mae_j = sum(r[0] for r in rows) / n
            mae_d = sum(r[1] for r in rows) / n
            total_j += sum(r[0] for r in rows)
            total_d += sum(r[1] for r in rows)
            count += n
            out["per_day_ahead"][str(ahead)] = {
                "quarters": n,
                "jeroen_mean_error": round(mae_j, 4),
                "dyntarnl_mean_error": round(mae_d, 4),
                "jeroen_bias": round(sum(r[2] for r in rows) / n, 4),
                "dyntarnl_bias": round(sum(r[3] for r in rows) / n, 4),
                "dyntarnl_closer": round(sum(1 for r in rows if r[1] < r[0]) / n, 3),
            }
        if count:
            out["jeroen_mean_error"] = round(total_j / count, 4)
            out["dyntarnl_mean_error"] = round(total_d / count, 4)
            out["better"] = "jeroen" if total_j < total_d else "dyntarnl" if total_d < total_j else "equal"
        return out

    def diagnostics(self, actual: Callable[[datetime], float | None]) -> dict[str, Any]:
        """Summaries only: the raw forecast stays private (jeroen.nl terms)."""
        ext, forecast = self.last, self.forecast
        return {
            "entity": self.entity,
            "mode": self.mode,
            "days": self.days,
            "value": self.value,
            "used_slots": 0 if ext is None else len(ext.used),
            "first": None if ext is None or not ext.used else ext.used[0].start.isoformat(),
            "last": None if ext is None or not ext.used else ext.used[-1].start.isoformat(),
            "made": None if forecast is None or forecast.made is None else forecast.made.isoformat(),
            "reason": None if ext is None else ext.reason,
            "issues": [] if forecast is None else forecast.issues,
            "band_all_in": 0 if forecast is None else forecast.band_all_in,
            "compare": self.compare,
            "runs_stored": len(self.runs),
            "quality": self.quality(actual),
            "uses_dyntarnl": self.uses_dyntarnl,
            "dyntarnl": {
                "available": self.hass.services.has_service(DYNTARNL, "get_prices"),
                "error": self.dyntarnl_error,
                "made": None if self.dyntarnl is None or self.dyntarnl.made is None else self.dyntarnl.made.isoformat(),
                "slots": 0 if self.dyntarnl is None else len(self.dyntarnl.slots),
                "issues": [] if self.dyntarnl is None else self.dyntarnl.issues,
                "runs_stored": len(self.dyntarnl_runs),
                "quality": self.quality(actual, runs=self.dyntarnl_runs),
            },
            "compare_sources": self.compare_sources(actual),
        }

    def chart(self) -> dict[str, Any] | None:
        """The forecast quarters used, with the band, for the panel's price chart (§3.5)."""
        ext = self.last
        if ext is None or not ext.used:
            return None
        return {
            "source": DYNTARNL_SOURCE if self.uses_dyntarnl else SOURCE,
            "value": self.value,
            "slots": [{"start": s.start.isoformat(), "market": s.market, "low": s.low, "high": s.high} for s in ext.used],
        }
