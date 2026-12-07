"""The price forecast in Home Assistant: jeroen.nl or DynTarNL (OPDRACHT-prijsvoorspelling-jeroen).

Reads the sensor of ha-jeroen-nl (chosen by the user; nothing is fetched from jeroen.nl by
ZEPHYR), extends the planner's horizon with it (``core/price_forecast.py``), keeps one forecast
run a day for the backtest (private: only in ZEPHYR's own storage, never in diagnostics or
exports) and works out its quality against the real prices.

DynTarNL (4-12): when its integration is installed, ZEPHYR asks its action ``dyntarnl.get_prices``
every hour and keeps one forecast run a day of it too, whichever source the planner uses. So the
two can be compared on the same days (``compare_sources``). Choosing a DynTarNL sensor as the
forecast entity makes the planner use DynTarNL's forecast.

EpexPredictor (7-12, opt-in): with *Measure EpexPredictor* on, ZEPHYR asks its public API every
6 h and keeps a run a day, only measured: the planner does not use it. ``compare_all`` sets all
sources side by side on the quarters they all forecast. Only its documented output is used.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, tzinfo
from typing import Any, Final

import aiohttp
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_PRICE_FORECAST_ANCHOR,
    CONF_PRICE_FORECAST_DAYS,
    CONF_PRICE_FORECAST_ENTITY,
    CONF_PRICE_FORECAST_EPEX,
    CONF_PRICE_FORECAST_MODE,
    CONF_PRICE_FORECAST_VALUE,
    CONF_TARIFF_COUNTRY,
    DOMAIN,
    LOGGER,
)
from .core.forecast_quality import (
    BAND_MIN_DAYS,
    BandRow,
    band_scale,
    choose_source,
    day_metrics,
    mean_metrics,
    price_kind,
    scaled_inside,
    suspect_offset,
    to_market,
)
from .core.price_forecast import (
    MODE_INDICATIVE,
    MODE_OFF,
    MODES,
    QUARTER,
    VALUE_LOW,
    VALUES,
    Anchor,
    Extension,
    Forecast,
    ForecastSlot,
    anchor,
    anchored,
    converted,
    extend_markets,
    parse_dyntarnl,
    parse_epex,
    parse_forecast,
    scaled,
)

ISSUE_FORMAT: Final = "price_forecast_format"
ISSUE_OFFSET: Final = "price_forecast_offset"
"""OPDRACHT-prijsverwachting §2.1.3: a source is off by a known part (e.g. the energy tax)."""
BAND_DAYS: Final = 14
"""Days of runs the band scale is learned from (§2.3)."""
ENERGY_TAX_2026: Final = 0.09161
"""Fallback when the tariffs are not known yet (the planner gives the day's own)."""
KEEP_RUNS: Final = timedelta(days=120)
SAVE_AFTER_HOUR: Final = 6
SOURCE: Final = {"name": "jeroen.nl", "url": "https://jeroen.nl"}
DYNTARNL: Final = "dyntarnl"
DYNTARNL_SOURCE: Final = {"name": "DynTarNL", "url": "https://github.com/mvanrijnen/ha-dyntarNL"}
DYNTARNL_EVERY: Final = timedelta(hours=1)
"""DynTarNL fetches its forecasts every 6 h by default; asking every hour is cheap (its own cache)."""
COMPARE_DAYS: Final = 30
EPEX: Final = "epex"
EPEX_SOURCE: Final = {"name": "EpexPredictor", "url": "https://github.com/b3nn0/EpexPredictor"}
EPEX_URL: Final = "https://epexpredictor.batzill.com/prices"
"""Its free public API (no guarantees, fair use): asked only with the option on, every 6 h."""
EPEX_EVERY: Final = timedelta(hours=6)
EPEX_TIMEOUT: Final = 30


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
        self.dyntarnl_kind: str = "market"
        """§2.1: the kind of DynTarNL's ``price_raw`` (``forecast_quality.KINDS``)."""
        self.dyntarnl_kind_how: dict[str, Any] = {"how": "documented"}
        """How the kind was found: ``documented`` (its README: bare, excl. VAT), ``published`` (its
        published quarters next to the known market price) or ``stored`` (an earlier finding)."""
        self.epex: Forecast | None = None
        """The last EpexPredictor forecast (None: off or not asked yet)."""
        self.epex_runs: list[dict[str, Any]] = []
        self.epex_error: str | None = None
        self.epex_kind: str = "market"
        self.epex_kind_how: dict[str, Any] = {"how": "documented"}
        """Its OpenAPI: ``total`` without surcharge or tax is the bare market price; checked against
        the known quarters like DynTarNL's."""
        self.tax_parts: Callable[[], tuple[float, float]] = lambda: (ENERGY_TAX_2026, 0.21)
        """(energy tax excl. VAT, VAT rate) of today; set by the planner from the tariffs."""
        self.actual: Callable[[datetime], float | None] = lambda _t: None
        """The real market price of a past quarter (set by the planner, from the cost log)."""
        self._known: dict[datetime, float] = {}
        """The known (Nord Pool) market prices of the horizon, by quarter start."""
        self.offsets: dict[str, dict[str, Any] | None] = {}
        self.anchor: Anchor | None = None
        """§2.5: the level difference at the last known prices (measured always, applied when on)."""
        self._scales: dict[int, float] = {}
        self._scales_at: datetime | None = None
        """§2.1.3 per source: the fixed offset of its last run's first day, or None."""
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
        self.anchor_on: bool = bool(options.get(CONF_PRICE_FORECAST_ANCHOR, False))
        was_on = getattr(self, "epex_on", False)
        self.epex_on: bool = bool(options.get(CONF_PRICE_FORECAST_EPEX, False))
        if self.epex_on and not was_on and getattr(self, "_started", False):
            self._on_epex_tick(dt_util.utcnow())  # just switched on: ask now, not in 6 h
        self.epex_region: str = "BE" if options.get(CONF_TARIFF_COUNTRY) == "BE" else "NL"

    @property
    def active(self) -> bool:
        return self.mode != MODE_OFF and bool(self.entity)

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.runs = [_repair_run(r) for r in data.get("runs", []) if isinstance(r, dict)]
        self.dyntarnl_runs = [r for r in data.get("dyntarnl_runs", []) if isinstance(r, dict)]
        self.epex_runs = [r for r in data.get("epex_runs", []) if isinstance(r, dict)]
        epex_kind = data.get("epex_kind")
        if isinstance(epex_kind, dict) and epex_kind.get("kind"):
            self.epex_kind = str(epex_kind["kind"])
            self.epex_kind_how = {**(epex_kind.get("how") or {}), "how": "stored"}
        kind = data.get("dyntarnl_kind")
        if isinstance(kind, dict) and kind.get("kind"):
            self.dyntarnl_kind = str(kind["kind"])
            self.dyntarnl_kind_how = {**(kind.get("how") or {}), "how": "stored"}
        self._loaded = True

    def async_start(self) -> Callable[[], None]:
        """Ask DynTarNL now (after the setup) and every hour; a no-op without its integration."""
        self._started = True
        unsubs = [
            async_call_later(self.hass, 60, self._on_dyntarnl_tick),
            async_track_time_interval(self.hass, self._on_dyntarnl_tick, DYNTARNL_EVERY),
            async_call_later(self.hass, 90, self._on_epex_tick),
            async_track_time_interval(self.hass, self._on_epex_tick, EPEX_EVERY),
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
        raw = parse_dyntarnl(response)
        energy_tax, vat = self.tax_parts()
        # §2.1: what kind of price is price_raw? From its published quarters next to the known price.
        pairs = [(value, known) for start, value in raw.published if (known := self._known_at(start)) is not None]
        found = price_kind(pairs, energy_tax, vat)
        if found is not None and (found[0] != self.dyntarnl_kind or self.dyntarnl_kind_how.get("how") != "published"):
            self.dyntarnl_kind, self.dyntarnl_kind_how = found
            LOGGER.info("DynTarNL price kind: %s (%s)", self.dyntarnl_kind, self.dyntarnl_kind_how)
            if self._loaded:
                self._store.async_delay_save(self._data, 10)
        kind = self.dyntarnl_kind
        forecast = raw if kind == "market" else converted(raw, lambda v: to_market(v, kind, energy_tax, vat))
        self.dyntarnl = forecast
        self._keep_run(forecast, dt_util.utcnow(), self.dyntarnl_runs)
        self.check_offsets()

    @callback
    def _on_epex_tick(self, _now: datetime) -> None:
        if self.epex_on:
            self.hass.async_create_background_task(self.async_refresh_epex(), "zephyr: EpexPredictor price forecast")

    async def async_refresh_epex(self) -> None:
        """Ask EpexPredictor's public API; keep a run a day for the comparison (measured only)."""
        params = {"region": self.epex_region, "unit": "EUR_PER_KWH", "timezone": "UTC"}
        try:
            session = async_get_clientsession(self.hass)
            async with session.get(EPEX_URL, params=params, timeout=aiohttp.ClientTimeout(total=EPEX_TIMEOUT)) as resp:
                if resp.status != 200:
                    self.epex_error = f"http_{resp.status}"
                    return
                response = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            self.epex_error = type(err).__name__
            return
        self.epex_error = None
        raw = parse_epex(response, dt_util.utcnow())
        energy_tax, vat = self.tax_parts()
        pairs = [(value, known) for start, value in raw.published if (known := self._known_at(start)) is not None]
        found = price_kind(pairs, energy_tax, vat)
        if found is not None and (found[0] != self.epex_kind or self.epex_kind_how.get("how") != "published"):
            self.epex_kind, self.epex_kind_how = found
            LOGGER.info("EpexPredictor price kind: %s (%s)", self.epex_kind, self.epex_kind_how)
            if self._loaded:
                self._store.async_delay_save(self._data, 10)
        kind = self.epex_kind
        forecast = raw if kind == "market" else converted(raw, lambda v: to_market(v, kind, energy_tax, vat))
        self.epex = forecast
        self._keep_run(forecast, dt_util.utcnow(), self.epex_runs)

    def _known_at(self, start: datetime) -> float | None:
        known = self._known.get(start)
        return known if known is not None else self.actual(start)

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
        self._known = {start: market for start, market, indicative in markets if not indicative}
        # §2.5: align with the last known prices (measured always; applied only when switched on).
        if self._known:
            self.anchor = anchor(self._known, forecast.slots, tz)
            if self.anchor_on and self.anchor.basis != "none":
                forecast = anchored(forecast, self.anchor.d, max(self._known) + QUARTER)
        else:
            self.anchor = None
        # §2.3: the band as learned (after 7 days), per day ahead; worked out once an hour.
        hour = now.replace(minute=0, second=0, microsecond=0)
        if self._scales_at != hour:
            self._scales = self.band_scales(self.dyntarnl_runs if self.uses_dyntarnl else self.runs)
            self._scales_at = hour
            self.check_offsets()
        scales = self._scales
        if scales:
            today = dt_util.as_local(now).date()
            forecast = scaled(forecast, lambda slot: scales.get((dt_util.as_local(slot.start).date() - today).days))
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
        return {
            "runs": self.runs,
            "dyntarnl_runs": self.dyntarnl_runs,
            "dyntarnl_kind": {"kind": self.dyntarnl_kind, "how": self.dyntarnl_kind_how},
            "epex_runs": self.epex_runs,
            "epex_kind": {"kind": self.epex_kind, "how": self.epex_kind_how},
        }

    def _rows(
        self, runs: Sequence[dict[str, Any]], actual: Callable[[datetime], float | None], days: int
    ) -> dict[int, dict[str, list[tuple[datetime, float, float, float, float]]]]:
        """Per day ahead and run: (start, market, low, high, real) of the quarters with a real price."""
        since = (dt_util.now().date() - timedelta(days=days)).isoformat()
        out: dict[int, dict[str, list[tuple[datetime, float, float, float, float]]]] = {}
        for run in runs:
            if run.get("day", "") < since:
                continue
            run_day = datetime.fromisoformat(run["day"]).date()
            for start, market, low, high in run.get("slots", []):
                moment = datetime.fromisoformat(start)
                real = actual(moment)
                if real is None:
                    continue
                ahead = (dt_util.as_local(moment).date() - run_day).days
                out.setdefault(ahead, {}).setdefault(run["day"], []).append((moment, market, low, high, real))
        return out

    @staticmethod
    def _whole_days(rows: Sequence[tuple[datetime, float, float, float, float]]) -> list[list[tuple[datetime, float, float, float, float]]]:
        """The rows split per local day, only days with all their quarters (92, 96 or 100)."""
        per_day: dict[Any, list[tuple[datetime, float, float, float, float]]] = {}
        for row in rows:
            per_day.setdefault(dt_util.as_local(row[0]).date(), []).append(row)
        whole = []
        for day, items in per_day.items():
            start = dt_util.start_of_local_day(day)
            quarters = round((dt_util.start_of_local_day(day + timedelta(days=1)) - start).total_seconds() / 900)
            if len({r[0] for r in items}) == quarters:
                whole.append(sorted(items))
        return whole

    def quality(
        self, actual: Callable[[datetime], float | None], days: int = 30, runs: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """Per day ahead: mean absolute error (€/kWh, bare), the share inside the band (raw and
        scaled, §2.3) and the order within whole days (§2.2)."""
        rows_by = self._rows(self.runs if runs is None else runs, actual, days)
        shift = self._run_anchors(self.runs if runs is None else runs, actual, days)
        band = self._rows(self.runs if runs is None else runs, actual, BAND_DAYS)
        out: dict[str, Any] = {}
        for ahead, per_run in sorted(rows_by.items()):
            rows = [r for items in per_run.values() for r in items]
            whole = [day for items in per_run.values() for day in self._whole_days(items)]
            band_rows = [BandRow(r[1], r[2], r[3], r[4]) for items in band.get(ahead, {}).values() for r in items]
            learned = len(band.get(ahead, {})) >= BAND_MIN_DAYS
            factor = band_scale(band_rows) if learned else 1.0
            out[str(ahead)] = {
                "quarters": len(rows),
                "mean_error": round(sum(abs(r[1] - r[4]) for r in rows) / len(rows), 4),
                # §2.5: the error had the run been aligned with the 6 hours of real prices before it.
                "mean_error_anchored": round(
                    sum(abs(r[1] + shift(r[0], day) - r[4]) for day, items in per_run.items() for r in items) / len(rows), 4
                ),
                "inside_band": round(sum(1 for r in rows if r[2] <= r[4] <= r[3]) / len(rows), 3),
                "inside_band_raw": scaled_inside(band_rows, 1.0),
                "band_scale": round(factor, 3),
                "band_days": len(band.get(ahead, {})),
                "inside_band_scaled": scaled_inside(band_rows, factor) if learned else None,
                **mean_metrics([day_metrics([r[1] for r in d], [r[4] for r in d]) for d in whole]),
            }
            for key in ("inside_band_raw", "inside_band_scaled"):
                if out[str(ahead)][key] is not None:
                    out[str(ahead)][key] = round(out[str(ahead)][key], 3)
        return out

    def _run_anchors(
        self, runs: Sequence[dict[str, Any]], actual: Callable[[datetime], float | None], days: int
    ) -> Callable[[datetime, str], float]:
        """§2.5 measured on the kept runs: per run the shift ``anchored`` would have given each
        quarter, from the real prices of the 6 hours before its first quarter."""
        since = (dt_util.now().date() - timedelta(days=days)).isoformat()
        tz = dt_util.get_default_time_zone()
        found: dict[str, tuple[float, datetime]] = {}
        for run in runs:
            if run.get("day", "") < since or not run.get("slots"):
                continue
            slots = [
                ForecastSlot(t, t + QUARTER, market, low, high, True)
                for start, market, low, high in run["slots"]
                if (t := datetime.fromisoformat(start))
            ]
            first = min(s.start for s in slots)
            known = {t: v for i in range(1, 25) if (v := actual(t := first - QUARTER * i)) is not None}
            a = anchor(known, slots, tz)
            found[run["day"]] = (a.d, first)

        def shift(moment: datetime, day: str) -> float:
            d, first = found.get(day, (0.0, moment))
            w = max(0.0, 1.0 - max((moment - first).total_seconds(), 0.0) / 86400)
            return d * w

        return shift

    def band_scales(self, runs: Sequence[dict[str, Any]]) -> dict[int, float]:
        """§2.3: per day ahead the learned band factor, only with ``BAND_MIN_DAYS`` days of runs."""
        band = self._rows(runs, self.actual, BAND_DAYS)
        out: dict[int, float] = {}
        for ahead, per_run in band.items():
            if len(per_run) >= BAND_MIN_DAYS:
                out[ahead] = band_scale([BandRow(r[1], r[2], r[3], r[4]) for items in per_run.values() for r in items])
        return out

    def _offset(self, runs: Sequence[dict[str, Any]]) -> dict[str, Any] | None:
        """§2.1.3: the fixed offset of the newest run whose first day has real prices."""
        energy_tax, vat = self.tax_parts()
        rows = self._rows(runs, self.actual, BAND_DAYS).get(1, {})
        for day in sorted(rows, reverse=True):
            found = suspect_offset([(r[1], r[4]) for r in rows[day]], energy_tax, vat)
            return None if found is None else {**found, "run": day}
        return None

    def check_offsets(self) -> None:
        """§2.1.3: a repair per source with a fixed offset; never corrected automatically."""
        for name, runs, label in (
            (DYNTARNL, self.dyntarnl_runs, DYNTARNL_SOURCE["name"]),
            ("jeroen", self.runs, SOURCE["name"]),
            (EPEX, self.epex_runs, EPEX_SOURCE["name"]),
        ):
            found = self._offset(runs)
            self.offsets[name] = found
            issue = f"{ISSUE_OFFSET}_{name}"
            if found is None:
                ir.async_delete_issue(self.hass, DOMAIN, issue)
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_OFFSET,
                translation_placeholders={"source": label, "amount": f"{found['amount']:.3f}", "part": str(found["part"])},
            )

    def compare_sources(self, actual: Callable[[datetime], float | None], days: int = COMPARE_DAYS) -> dict[str, Any] | None:
        """Which forecast was better: jeroen.nl against DynTarNL on the quarters both forecast
        (the same run day and quarter), per day ahead. Only error figures, no forecast values
        (jeroen.nl's are private). §2.4: the choice by offset, order, level, then mean error. None
        without runs of both."""
        if not self.runs or not self.dyntarnl_runs:
            return None
        since = (dt_util.now().date() - timedelta(days=days)).isoformat()
        theirs = {(r["day"], s[0]): s[1] for r in self.dyntarnl_runs if r.get("day", "") >= since for s in r.get("slots", [])}
        stats: dict[int, list[tuple[datetime, float, float, float]]] = {}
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
                stats.setdefault(ahead, []).append((moment, market, other, real))
        out: dict[str, Any] = {"days": len(days_seen), "per_day_ahead": {}}
        total_j = total_d = 0.0
        count = 0
        early: dict[str, list[dict[str, Any]]] = {"jeroen": [], DYNTARNL: []}
        for ahead, rows in sorted(stats.items()):
            n = len(rows)
            mae_j = sum(abs(r[1] - r[3]) for r in rows) / n
            mae_d = sum(abs(r[2] - r[3]) for r in rows) / n
            total_j += mae_j * n
            total_d += mae_d * n
            count += n
            whole = self._whole_days([(r[0], r[1], r[2], 0.0, r[3]) for r in rows])
            j = mean_metrics([day_metrics([r[1] for r in d], [r[4] for r in d]) for d in whole])
            d = mean_metrics([day_metrics([r[2] for r in day], [r[4] for r in day]) for day in whole])
            item: dict[str, Any] = {
                "quarters": n,
                "jeroen_mean_error": round(mae_j, 4),
                "dyntarnl_mean_error": round(mae_d, 4),
                "jeroen_bias": round(sum(r[1] - r[3] for r in rows) / n, 4),
                "dyntarnl_bias": round(sum(r[2] - r[3] for r in rows) / n, 4),
                "dyntarnl_closer": round(sum(1 for r in rows if abs(r[2] - r[3]) < abs(r[1] - r[3])) / n, 3),
                "whole_days": j["days"],
            }
            for key in ("rank_corr", "cheap_hit", "dear_hit", "level_bias", "spread_error"):
                item[f"jeroen_{key}"], item[f"dyntarnl_{key}"] = j[key], d[key]
                if j[key] is not None and d[key] is not None:
                    lower_is_better = key in ("level_bias", "spread_error")
                    a, b = (abs(j[key]), abs(d[key])) if lower_is_better else (-j[key], -d[key])
                    item[f"{key}_better"] = "jeroen" if a < b else "dyntarnl" if b < a else "equal"
            out["per_day_ahead"][str(ahead)] = item
            if 1 <= ahead <= 3:
                early["jeroen"].append(j)
                early[DYNTARNL].append(d)
        if count:
            out["jeroen_mean_error"] = round(total_j / count, 4)
            out["dyntarnl_mean_error"] = round(total_d / count, 4)

            def avg(items: list[dict[str, Any]], key: str) -> float | None:
                values = [float(i[key]) for i in items if i.get(key) is not None]
                return sum(values) / len(values) if values else None

            choice = choose_source(
                {
                    "jeroen": {
                        "suspect": self.offsets.get("jeroen") is not None,
                        "rank_corr": avg(early["jeroen"], "rank_corr"),
                        "level_bias": avg(early["jeroen"], "level_bias"),
                        "mean_error": out["jeroen_mean_error"],
                    },
                    DYNTARNL: {
                        "suspect": self.offsets.get(DYNTARNL) is not None,
                        "rank_corr": avg(early[DYNTARNL], "rank_corr"),
                        "level_bias": avg(early[DYNTARNL], "level_bias"),
                        "mean_error": out["dyntarnl_mean_error"],
                    },
                },
                len(days_seen),
            )
            out["better"] = choice["better"]
            out["choice"] = choice
        return out

    def _all_runs(self) -> dict[str, list[dict[str, Any]]]:
        return {name: runs for name, runs in (("jeroen", self.runs), (DYNTARNL, self.dyntarnl_runs), (EPEX, self.epex_runs)) if runs}

    def compare_all(self, actual: Callable[[datetime], float | None], days: int = COMPARE_DAYS) -> dict[str, Any] | None:
        """All sources with runs side by side, on the quarters they all forecast (same run day and
        quarter), per day ahead: mean error, bias, order and level per source, and the §2.4 choice.
        Error figures only. None with fewer than two sources."""
        sources = self._all_runs()
        if len(sources) < 2:
            return None
        names = sorted(sources)
        since = (dt_util.now().date() - timedelta(days=days)).isoformat()
        values = {
            name: {(r["day"], s[0]): s[1] for r in runs if r.get("day", "") >= since for s in r.get("slots", [])}
            for name, runs in sources.items()
        }
        common = set.intersection(*(set(v) for v in values.values()))
        stats: dict[int, list[tuple[datetime, list[float], float]]] = {}
        days_seen: set[str] = set()
        for day, start in common:
            moment = datetime.fromisoformat(start)
            real = actual(moment)
            if real is None:
                continue
            days_seen.add(day)
            ahead = (dt_util.as_local(moment).date() - datetime.fromisoformat(day).date()).days
            stats.setdefault(ahead, []).append((moment, [values[n][(day, start)] for n in names], real))
        out: dict[str, Any] = {"sources": names, "days": len(days_seen), "per_day_ahead": {}}
        early: dict[str, list[dict[str, Any]]] = {n: [] for n in names}
        totals = dict.fromkeys(names, 0.0)
        count = 0
        for ahead, rows in sorted(stats.items()):
            n_rows = len(rows)
            count += n_rows
            item: dict[str, Any] = {"quarters": n_rows}
            for i, name in enumerate(names):
                mae = sum(abs(r[1][i] - r[2]) for r in rows) / n_rows
                totals[name] += mae * n_rows
                whole = self._whole_days([(r[0], r[1][i], 0.0, 0.0, r[2]) for r in rows])
                metrics = mean_metrics([day_metrics([x[1] for x in d], [x[4] for x in d]) for d in whole])
                item[name] = {
                    "mean_error": round(mae, 4),
                    "bias": round(sum(r[1][i] - r[2] for r in rows) / n_rows, 4),
                    **{k: metrics[k] for k in ("rank_corr", "cheap_hit", "dear_hit", "level_bias", "spread_error")},
                }
                item["whole_days"] = metrics["days"]
                if 1 <= ahead <= 3:
                    early[name].append(metrics)
            out["per_day_ahead"][str(ahead)] = item
        if count:
            out["mean_error"] = {name: round(totals[name] / count, 4) for name in names}

            def avg(items: list[dict[str, Any]], key: str) -> float | None:
                found = [float(i[key]) for i in items if i.get(key) is not None]
                return sum(found) / len(found) if found else None

            choice = choose_source(
                {
                    name: {
                        "suspect": self.offsets.get(name) is not None,
                        "rank_corr": avg(early[name], "rank_corr"),
                        "level_bias": avg(early[name], "level_bias"),
                        "mean_error": out["mean_error"][name],
                    }
                    for name in names
                },
                len(days_seen),
            )
            out["better"], out["choice"] = choice["better"], choice
        return out

    def panel(self, actual: Callable[[datetime], float | None]) -> dict[str, Any]:
        """§2.6, Diagnose: the quality per source and day ahead, the comparison and the choice, and a
        fixed offset per source. Error figures only, no forecast values (jeroen.nl's are private)."""
        return {
            "mode": self.mode,
            "uses_dyntarnl": self.uses_dyntarnl,
            "anchor_on": self.anchor_on,
            "sources": {
                "jeroen": {
                    "name": SOURCE["name"],
                    "runs": len(self.runs),
                    "quality": self.quality(actual),
                    "suspect_offset": self.offsets.get("jeroen"),
                },
                DYNTARNL: {
                    "name": DYNTARNL_SOURCE["name"],
                    "runs": len(self.dyntarnl_runs),
                    "quality": self.quality(actual, runs=self.dyntarnl_runs),
                    "suspect_offset": self.offsets.get(DYNTARNL),
                },
                EPEX: {
                    "name": EPEX_SOURCE["name"],
                    "on": self.epex_on,
                    "runs": len(self.epex_runs),
                    "quality": self.quality(actual, runs=self.epex_runs),
                    "suspect_offset": self.offsets.get(EPEX),
                },
            },
            "compare": self.compare_sources(actual),
            # All sources with runs, on the quarters they all forecast (EpexPredictor included).
            "compare_all": self.compare_all(actual),
        }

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
            # §2.5: hours between the run and its first used quarter, and the alignment.
            "run_age_h": None
            if ext is None or not ext.used or forecast is None or forecast.made is None
            else round((ext.used[0].start - forecast.made).total_seconds() / 3600, 1),
            "anchor": None if self.anchor is None else {**self.anchor.as_dict(), "applied": self.anchor_on and self.anchor.basis != "none"},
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
                # §2.1: what kind of price DynTarNL gives, how that was found, and a fixed offset.
                "price_kind": self.dyntarnl_kind,
                "price_kind_how": self.dyntarnl_kind_how,
                "suspect_offset": self.offsets.get(DYNTARNL),
            },
            "suspect_offset": self.offsets.get("jeroen"),
            "compare_sources": self.compare_sources(actual),
            "epex": {
                "on": self.epex_on,
                "region": self.epex_region,
                "error": self.epex_error,
                "made": None if self.epex is None or self.epex.made is None else self.epex.made.isoformat(),
                "slots": 0 if self.epex is None else len(self.epex.slots),
                "issues": [] if self.epex is None else self.epex.issues,
                "runs_stored": len(self.epex_runs),
                "quality": self.quality(actual, runs=self.epex_runs),
                "price_kind": self.epex_kind,
                "price_kind_how": self.epex_kind_how,
                "suspect_offset": self.offsets.get(EPEX),
            },
            "compare_all": self.compare_all(actual),
        }

    def chart(self) -> dict[str, Any] | None:
        """The forecast quarters used, with the band, for the panel's price chart (§3.5)."""
        ext, forecast = self.last, self.forecast
        if ext is None or not ext.used:
            return None
        made = None if forecast is None or forecast.made is None else forecast.made
        return {
            "source": DYNTARNL_SOURCE if self.uses_dyntarnl else SOURCE,
            "value": self.value,
            # §2.6: how old the run is at its first used quarter, and the alignment when applied.
            "made": None if made is None else made.isoformat(),
            "run_age_h": None if made is None else round((ext.used[0].start - made).total_seconds() / 3600, 1),
            "anchor": None
            if self.anchor is None or not self.anchor_on or self.anchor.basis == "none"
            else {"d": round(self.anchor.d, 4), "basis": self.anchor.basis},
            "slots": [{"start": s.start.isoformat(), "market": s.market, "low": s.low, "high": s.high} for s in ext.used],
        }
