"""Stores the solar forecast and the real production every day (B31, B32).

* 23:00:30 local time: the forecast for tomorrow (day-ahead), from the
  ``detailedForecast`` attribute of the chosen forecast sensor (Solcast), or without one
  from the solar forecast of Home Assistant's Energy dashboard.
* Every full hour: the production counter (kWh), for the production per hour.

Kept in ZEPHYR's own storage (400 days) and shown in the diagnostics.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from itertools import pairwise
from typing import Any, cast

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_SOLAR_FORECAST, DOMAIN, LOGGER
from .core.solar_history import (
    ForecastPeriod,
    SolarHistory,
    bin_wh_hours,
    forecast_lengths,
    parse_detailed_forecast,
    periods_from_wh_hours,
)
from .solar_counters import counters_view, solar_counter_entities, solar_counter_total

STORAGE_VERSION = 1
FORECAST_AT = (23, 0, 30)


ENERGY_REFRESH = timedelta(minutes=30)
"""How often the forecast of the Energy dashboard is read again (the sources update hourly or less)."""
PERIOD_END_DOMAINS = frozenset({"forecast_solar"})
"""Energy-dashboard forecasts whose times are the end of each period (issue #394, notes.md)."""


SOLCAST_PLATFORM = "solcast_solar"
SOLCAST_DAYS = ("forecast_today", "forecast_tomorrow", *(f"forecast_day_{n}" for n in range(3, 8)))
"""The day sensors of one Solcast entry (translation keys), in order (OPDRACHT-solcast-andere-dag-nl-namen)."""
NAME_PAIRS = (
    ("forecast_today", "forecast_tomorrow"),
    ("voorspelling_vandaag", "voorspelling_morgen"),
    ("prognose_heute", "prognose_morgen"),
)
"""Without the entity registry (a YAML or template sensor): the sibling by its entity id."""


def solcast_day(entry: Any) -> int | None:
    """Place of a Solcast day sensor in ``SOLCAST_DAYS`` (by its translation key, else the end of
    its unique id), None for another sensor."""
    key = entry.translation_key
    if key in SOLCAST_DAYS:
        return SOLCAST_DAYS.index(key)
    unique = str(entry.unique_id or "")
    return next((i for i, day in enumerate(SOLCAST_DAYS) if unique.endswith(day)), None)


def solar_entities(hass: HomeAssistant | None, entity: str | None) -> list[str]:
    """The chosen forecast sensor and the other days of the same Solcast entry, so the horizon
    has every day the forecast offers.

    The other days are found in the entity registry (platform, config entry, translation key),
    whatever the language of the entity ids; without a registry entry, by the entity id
    (today ↔ tomorrow in English, Dutch or German)."""
    if not entity:
        return []
    if hass is not None:
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(hass)
        chosen = registry.async_get(entity)
        if chosen is not None and chosen.platform == SOLCAST_PLATFORM and chosen.config_entry_id:
            days = sorted(
                (
                    (day, e.entity_id)
                    for e in er.async_entries_for_config_entry(registry, chosen.config_entry_id)
                    if e.domain == "sensor" and e.disabled_by is None and (day := solcast_day(e)) is not None
                ),
            )
            found = [entity_id for _day, entity_id in days]
            if found:
                return [entity, *(e for e in found if e != entity)]
    out = [entity]
    for today, tomorrow in NAME_PAIRS:
        for a, b in ((tomorrow, today), (today, tomorrow)):
            if entity.endswith(a):
                out.append(entity[: -len(a)] + b)
    return out


class SolarRecorder:
    """Solar history (forecast against production) and the forecast for the planner.

    The forecast comes from the chosen sensor (Solcast, with half-hour detail and the 10/90 %
    bounds), or, without one, from the solar forecast in Home Assistant's Energy dashboard
    (Forecast.Solar, Solcast, Open-Meteo and every other integration that provides one).
    """

    def __init__(self, hass: HomeAssistant, entry_id: str, options: dict[str, Any]) -> None:
        self.hass = hass
        self.forecast_entity: str | None = options.get(CONF_SOLAR_FORECAST)
        self.energy_entities: list[str] = solar_counter_entities(options)
        self.history = SolarHistory()
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.solar_history")
        self._energy_periods: list[ForecastPeriod] = []
        self.energy_sources: list[str] = []
        """Integrations whose forecast is used from the Energy dashboard (domains)."""

    @property
    def enabled(self) -> bool:
        return True  # the Energy dashboard may have a forecast even without any setting

    @property
    def source(self) -> str | None:
        """Where the forecast comes from: the sensor, ``energy:<domains>`` or nothing."""
        if self.forecast_entity:
            return self.forecast_entity
        return f"energy:{','.join(self.energy_sources)}" if self._energy_periods else None

    def forecast_days(self) -> dict[str, float]:
        """kWh per local day in the forecast, for the diagnostics."""
        days: dict[str, float] = {}
        periods = self.forecast_periods()
        starts = [dt_util.parse_datetime(p.start) for p in periods]
        valid = sorted(t for t in starts if t is not None)
        step = min((b - a for a, b in pairwise(valid) if b > a), default=timedelta(minutes=30))
        hours = step.total_seconds() / 3600
        for period, start in zip(periods, starts, strict=True):
            if start is None:
                continue
            day = dt_util.as_local(start).date().isoformat()
            days[day] = round(days.get(day, 0.0) + period.estimate * hours, 2)
        return days

    def forecast_periods(self) -> list[ForecastPeriod]:
        if self.forecast_entity:
            periods: list[ForecastPeriod] = []
            seen: set[datetime] = set()
            for entity in solar_entities(self.hass, self.forecast_entity):
                state = self.hass.states.get(entity)
                if state is None:
                    continue
                for period in parse_detailed_forecast(state.attributes.get("detailedForecast")):
                    # Days that overlap (today's sensor runs into tomorrow) count once.
                    start = dt_util.parse_datetime(period.start)
                    if start is None or start in seen:
                        continue
                    seen.add(start)
                    periods.append(period)
            return periods
        return list(self._energy_periods)

    async def async_refresh_energy(self, _now: datetime | None = None) -> None:
        """Read the solar forecast of the Energy dashboard (sum over its forecast integrations)."""
        try:
            from homeassistant.components.energy.data import async_get_manager
            from homeassistant.components.energy.websocket_api import async_get_energy_platforms
        except ImportError:  # pragma: no cover - energy not available
            return
        if "energy" not in self.hass.config.components:
            return
        manager = await async_get_manager(self.hass)
        prefs: Mapping[str, Any] = cast(Mapping[str, Any], manager.data or {})
        entries: list[str] = [
            entry_id
            for source in prefs.get("energy_sources", [])
            if source.get("type") == "solar"
            for entry_id in source.get("config_entry_solar_forecast") or []
        ]
        platforms = await async_get_energy_platforms(self.hass)
        total: dict[str, float] = {}
        domains: list[str] = []
        for entry_id in dict.fromkeys(entries):
            entry = self.hass.config_entries.async_get_entry(entry_id)
            if entry is None or entry.domain not in platforms:
                continue
            try:
                forecast = await platforms[entry.domain](self.hass, entry_id)
            except Exception as err:  # one broken source must not stop the others
                LOGGER.debug("Solar forecast of %s failed: %s", entry.domain, err)
                continue
            wh_hours: Mapping[str, Any] = cast(Mapping[str, Any], forecast or {}).get("wh_hours") or {}
            # Issue #394: aligned to whole periods per source, so sources with another sunrise add
            # up per hour; Forecast.Solar gives the energy up to each time (notes.md).
            for key, wh in bin_wh_hours(wh_hours, period_end=entry.domain in PERIOD_END_DOMAINS).items():
                total[key] = total.get(key, 0.0) + wh
            if entry.domain not in domains:
                domains.append(entry.domain)
        self._energy_periods = periods_from_wh_hours(total)
        self.energy_sources = domains

    async def async_start(self) -> Callable[[], None]:
        self.history = SolarHistory.from_dict(await self._store.async_load())
        unsubs: list[Callable[[], None]] = []
        if self.energy_entities:
            unsubs.append(async_track_time_change(self.hass, self._on_hour, minute=0, second=5))
        hour, minute, second = FORECAST_AT
        unsubs.append(async_track_time_change(self.hass, self._on_evening, hour=hour, minute=minute, second=second))
        if not self.forecast_entity:
            try:
                await self.async_refresh_energy()
            except Exception:  # the forecast is a nice-to-have at start
                LOGGER.exception("Solar forecast from the Energy dashboard failed")
            unsubs.append(async_track_time_interval(self.hass, self._on_refresh, ENERGY_REFRESH))

        def stop() -> None:
            for unsub in unsubs:
                unsub()

        return stop

    @callback
    def _on_hour(self, now: datetime) -> None:
        self.record_counter(dt_util.as_local(now))

    @callback
    def _on_refresh(self, now: datetime) -> None:
        self.hass.async_create_task(self.async_refresh_energy(now), "zephyr: solar forecast from the Energy dashboard")

    @callback
    def _on_evening(self, now: datetime) -> None:
        self.record_forecast(dt_util.as_local(now))

    def record_counter(self, local_now: datetime) -> None:
        kwh = solar_counter_total(self.hass, self.energy_entities)
        if kwh is None:
            return  # no counter, or one is not readable: skip this hour
        self.history.record_counter(local_now.date().isoformat(), local_now.hour, kwh)
        self._store.async_delay_save(self.history.as_dict, 10)

    def record_forecast(self, local_now: datetime) -> None:
        periods = self.forecast_periods()
        source = self.source
        if not periods or source is None:
            return
        day = (local_now.date() + timedelta(days=1)).isoformat()
        # Only the periods of that day: some sources also list the edges of other days.
        periods = [p for p in periods if dt_util.as_local(datetime.fromisoformat(p.start)).date().isoformat() == day]
        if self.history.record_forecast(day, local_now.isoformat(), source, periods):
            self._store.async_delay_save(self.history.as_dict, 10)
        else:
            LOGGER.debug("No solar forecast for %s in %s", day, source)

    def _energy_tomorrow(self) -> dict[str, Any] | None:
        """Issue #394: the Energy dashboard's forecast for tomorrow, as ZEPHYR plans with it."""
        if self.forecast_entity or not self._energy_periods:
            return None
        day = (dt_util.now().date() + timedelta(days=1)).isoformat()
        periods = [p for p in self._energy_periods if dt_util.as_local(datetime.fromisoformat(p.start)).date().isoformat() == day]
        lengths = forecast_lengths(periods)
        return {"kwh": round(sum(p.estimate * h for p, h in zip(periods, lengths, strict=True)), 3), "periods": len(periods)}

    def diagnostics(self) -> dict[str, Any]:
        recent = sorted(self.history.days)[-3:]
        return {
            "forecast_entity": self.forecast_entity,
            "forecast_source": self.source,
            "energy_sources": self.energy_sources,
            "energy_counters": counters_view(self.hass, self.energy_entities),
            "energy_tomorrow": self._energy_tomorrow(),
            "days_stored": len(self.history.days),
            "summary": self.history.summary(60),
            "recent": {day: self.history.days[day] for day in recent},
        }
