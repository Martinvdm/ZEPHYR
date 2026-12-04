"""Use of a large consumer against the outdoor temperature (OPDRACHT-verbruikers-temperatuur).

Per consumer with *Op buitentemperatuur* (``temperature``): once a day the use per day (from
the recorder's statistics of its energy counter) and the degree days per day (outdoor
temperature per hour, from the outdoor sensor or the weather entity) of the last 30 days,
a straight line through them (``core.degree_days``), and every hour a forecast for today and
tomorrow from the hourly weather forecast. Per day the forecast is kept, so the next day shows
*expected* next to *measured*.

Step 2: the planner corrects its profiles with it (``corrections``): a × (expected degree days
of the day − the mean of the last 14 days), spread over the hours by the consumer's own profile.
The house profile and the profile of the excluded part (B41) already hold the mean of those days.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_change, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_EXCLUDED_AIRCOS, CONF_EXCLUDED_CLIMATE, CONF_EXCLUDED_ENERGY, CONF_WEATHER_ENTITY, DOMAIN, LOGGER
from .core.aircos import AircoConfig, aircos_from_options
from .core.degree_days import baseline_kwh, daily_degree_days, day_correction, fit, spread_over_hours
from .core.plan_check import consumer_check

if TYPE_CHECKING:
    from . import ZephyrRuntime

LEARN_DAYS: Final = 31
FIRST_RUN_S: Final = 120.0
"""After the start: the rest of the setup first (OPDRACHT-snelle-opstart)."""
FORECAST_EVERY: Final = timedelta(hours=1)
KEEP_EXPECTED: Final = 14

HourlyTemps = dict[str, list[float | None]]
"""Local ISO date → 24 temperatures (°C), None for a missing hour."""


class TemperatureUse:
    """Learns and forecasts the use of the consumers that follow the outdoor temperature."""

    def __init__(self, hass: HomeAssistant, entry_id: str, options: Mapping[str, Any], runtime: ZephyrRuntime) -> None:
        self.hass = hass
        self.runtime = runtime
        self.consumers: list[AircoConfig] = [
            a
            for a in aircos_from_options(
                options, energy_key=CONF_EXCLUDED_ENERGY, climate_key=CONF_EXCLUDED_CLIMATE, list_key=CONF_EXCLUDED_AIRCOS
            )
            if a.temperature
        ]
        self.weather_entity: str | None = options.get(CONF_WEATHER_ENTITY) or None
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}.temperature_use")
        self.learned: dict[str, dict[str, Any]] = {}
        """Per consumer id: the fit, the days behind it and its hourly shape."""
        self.expected: dict[str, dict[str, float]] = {}
        """Per consumer id: day → the kWh forecast for that day (the last one made before it ended)."""
        self.forecast: dict[str, dict[str, Any]] = {}
        self.last_learn: str | None = None
        self.error: str | None = None

    @property
    def enabled(self) -> bool:
        return bool(self.consumers)

    async def async_start(self) -> Callable[[], None]:
        stored = await self._store.async_load() or {}
        self.learned = dict(stored.get("learned") or {})
        self.expected = {k: dict(v) for k, v in (stored.get("expected") or {}).items()}
        self.last_learn = stored.get("last_learn")
        unsubs = [
            async_call_later(self.hass, FIRST_RUN_S, self._on_first),
            async_track_time_change(self.hass, self._on_night, hour=0, minute=20, second=0),
            async_track_time_interval(self.hass, self._on_hour, FORECAST_EVERY),
        ]

        def stop() -> None:
            for unsub in unsubs:
                unsub()

        return stop

    @callback
    def _on_first(self, _now: datetime) -> None:
        self.hass.async_create_background_task(self.async_run(learn=True), "zephyr: use against the outdoor temperature")

    @callback
    def _on_night(self, _now: datetime) -> None:
        self.hass.async_create_background_task(self.async_run(learn=True), "zephyr: use against the outdoor temperature")

    @callback
    def _on_hour(self, _now: datetime) -> None:
        self.hass.async_create_background_task(self.async_run(learn=False), "zephyr: outdoor temperature forecast")

    def _weather(self) -> str | None:
        if self.weather_entity:
            return self.weather_entity
        states = self.hass.states.async_all("weather")
        return states[0].entity_id if states else None

    async def async_run(self, learn: bool) -> None:
        if not self.consumers:
            return
        try:
            if learn:
                await self._learn()
            await self._forecast()
            self.error = None
        except Exception as err:  # the planner goes on without it
            self.error = type(err).__name__
            LOGGER.debug("Use against the outdoor temperature failed", exc_info=True)
        self._store.async_delay_save(self._data, 30)

    def _data(self) -> dict[str, Any]:
        return {"learned": self.learned, "expected": self.expected, "last_learn": self.last_learn}

    # --- learning ------------------------------------------------------------------------

    async def _learn(self) -> None:
        today = dt_util.now().date()
        start = dt_util.start_of_local_day(today - timedelta(days=LEARN_DAYS))
        end = dt_util.start_of_local_day(today)
        for consumer in self.consumers:
            kwh_hours: dict[datetime, float] = {}
            for counter in consumer.energy_entities:  # a heat pump may have more counters: added up
                for at, kwh in (await async_energy_per_hour(self.hass, counter, start, end)).items():
                    kwh_hours[at] = kwh_hours.get(at, 0.0) + kwh
            temps = await async_temperature_per_hour(self.hass, consumer.outdoor_entity or self._weather(), start, end)
            per_day = _per_day(kwh_hours)
            dd = daily_degree_days(temps, consumer.heating_limit_c)
            days = {d: (dd[d], per_day[d]) for d in sorted(per_day) if d in dd}
            result = fit(days)
            self.learned[consumer.id] = {
                "fit": result.as_dict(),
                "days": {d: [round(x, 3), round(k, 3)] for d, (x, k) in days.items()},
                "shape": _shape(kwh_hours),
                "source": "outdoor_entity" if consumer.outdoor_entity else "weather",
            }
        self.last_learn = dt_util.utcnow().isoformat(timespec="seconds")

    # --- forecast ------------------------------------------------------------------------

    async def _forecast(self) -> None:
        now = dt_util.now()
        today = now.date()
        for consumer in self.consumers:
            learned = self.learned.get(consumer.id)
            entity = consumer.outdoor_entity or self._weather()
            past = await async_temperature_per_hour(self.hass, entity, dt_util.start_of_local_day(today - timedelta(days=1)), now)
            ahead = await async_hourly_forecast(self.hass, self._weather())
            temps = _merge(past, ahead)
            dd = daily_degree_days(temps, consumer.heating_limit_c)
            out: dict[str, Any] = {"degree_days": {d: dd[d] for d in sorted(dd) if d >= today.isoformat()}}
            f = (learned or {}).get("fit") or {}
            if f.get("active"):
                kwh = {d: round(max(0.0, f["kwh_per_degree_day"] * x + f["standby_kwh"]), 3) for d, x in out["degree_days"].items()}
                out["kwh"] = kwh
                bucket = self.expected.setdefault(consumer.id, {})
                for d, value in kwh.items():
                    bucket[d] = value  # the last forecast before the day ends counts
                for old in sorted(bucket)[:-KEEP_EXPECTED]:
                    del bucket[old]
            self.forecast[consumer.id] = out

    # --- for the planner -----------------------------------------------------------------

    def corrections(self, day: str) -> dict[str, Any] | None:
        """For one local day: the correction per hour (kWh, 24 values) summed over the consumers
        with an active line and a forecast for that day. ``hours``: of the consumers the battery
        may not feed (B41), split by the planner between the house and the excluded profile with
        their ``baseline_kwh`` (mean kWh per day of the last 14 days); ``house_hours``: of the
        consumers that may run from the battery, all in the house profile. None without any."""
        hours = [0.0] * 24
        house_hours = [0.0] * 24
        baseline = 0.0
        delta_day = 0.0
        used = False
        for consumer in self.consumers:
            learned = self.learned.get(consumer.id) or {}
            dd = (self.forecast.get(consumer.id) or {}).get("degree_days", {}).get(day)
            if dd is None:
                continue
            delta = day_correction(learned.get("fit") or {}, learned.get("days") or {}, float(dd))
            if delta is None:
                continue
            used = True
            delta_day += delta
            target = hours if consumer.not_from_battery else house_hours
            if consumer.not_from_battery:
                baseline += baseline_kwh(learned.get("days") or {})
            for h, kwh in enumerate(spread_over_hours(delta, learned.get("shape") or [])):
                target[h] += kwh
        if not used:
            return None
        return {"hours": hours, "house_hours": house_hours, "delta_kwh": round(delta_day, 3), "baseline_kwh": round(baseline, 3)}

    # --- views ---------------------------------------------------------------------------

    def learned_view(self, consumer_id: str) -> dict[str, Any] | None:
        """For settings/get: what was learned, and yesterday expected against measured."""
        learned = self.learned.get(consumer_id)
        if learned is None:
            return None
        f = learned.get("fit") or {}
        yesterday = (dt_util.now().date() - timedelta(days=1)).isoformat()
        measured = (learned.get("days") or {}).get(yesterday)
        return {
            "kwh_per_degree_day": f.get("kwh_per_degree_day"),
            "standby_w": f.get("standby_w"),
            "days": f.get("cold_days"),
            "needed_days": f.get("needed_days"),
            "active": f.get("active"),
            "reason": f.get("reason"),
            "yesterday_expected": self.expected.get(consumer_id, {}).get(yesterday),
            "yesterday_measured": None if measured is None else measured[1],
            "today_kwh": (self.forecast.get(consumer_id, {}).get("kwh") or {}).get(dt_util.now().date().isoformat()),
        }

    def plan_consumers(self) -> list[dict[str, Any]]:
        """Plan Nu: the consumers the battery may feed (a heat pump) as ordinary consumers, with the
        forecast per day and its spread over the hours (their own hourly profile). They are already
        in the house load of the plan; this only shows their part of it."""
        out: list[dict[str, Any]] = []
        for consumer in self.consumers:
            if consumer.not_from_battery:
                continue
            kwh = (self.forecast.get(consumer.id) or {}).get("kwh") or {}
            shape = (self.learned.get(consumer.id) or {}).get("shape") or []
            out.append(
                {
                    "id": consumer.id,
                    "name": consumer.name or None,
                    "kind": consumer.kind,
                    "from_battery": True,
                    "days": {
                        day: {"kwh": value, "hours": [round(x, 3) for x in spread_over_hours(value, shape)]}
                        for day, value in sorted(kwh.items())
                    },
                }
            )
        return out

    def day_check(self, day: str) -> list[dict[str, Any]]:
        """Plan against reality: per consumer the forecast for ``day`` against what its counters measured."""
        measured = {c.id: (self.learned.get(c.id) or {}).get("days") or {} for c in self.consumers}
        return consumer_check(day, [(c.id, c.kind) for c in self.consumers], self.expected, measured)

    def diagnostics(self) -> dict[str, Any]:
        return {
            "weather_entity": self._weather(),
            "last_learn": self.last_learn,
            "error": self.error,
            "corrections": {
                d: {k: v for k, v in (self.corrections(d) or {}).items() if k not in ("hours", "house_hours")}
                for d in (dt_util.now().date().isoformat(), (dt_util.now().date() + timedelta(days=1)).isoformat())
            },
            "consumers": {
                c.id: {
                    "kind": c.kind,
                    "not_from_battery": c.not_from_battery,
                    "counters": len(c.energy_entities),
                    "heating_limit_c": c.heating_limit_c,
                    "outdoor": "sensor" if c.outdoor_entity else "weather",
                    "learned": self.learned.get(c.id),
                    "forecast": self.forecast.get(c.id),
                    "expected": self.expected.get(c.id),
                }
                for c in self.consumers
            },
        }


# --- reading the recorder and the weather ---------------------------------------------------


def _per_day(kwh_hours: Mapping[datetime, float]) -> dict[str, float]:
    """kWh per local day; only days with at least 20 hours (a counter gap makes a day too low)."""
    totals: dict[str, float] = {}
    hours: dict[str, int] = {}
    for at, kwh in kwh_hours.items():
        day = dt_util.as_local(at).date().isoformat()
        totals[day] = totals.get(day, 0.0) + kwh
        hours[day] = hours.get(day, 0) + 1
    return {d: round(v, 3) for d, v in totals.items() if hours[d] >= 20}


def _shape(kwh_hours: Mapping[datetime, float]) -> list[float]:
    """The consumer's own hourly profile: mean kWh per hour of the day."""
    sums, counts = [0.0] * 24, [0] * 24
    for at, kwh in kwh_hours.items():
        h = dt_util.as_local(at).hour
        sums[h] += kwh
        counts[h] += 1
    return [round(s / c, 4) if c else 0.0 for s, c in zip(sums, counts, strict=True)]


def _merge(past: HourlyTemps, ahead: HourlyTemps) -> HourlyTemps:
    out = {d: list(v) for d, v in past.items()}
    for day, hours in ahead.items():
        row = out.setdefault(day, [None] * 24)
        for h, t in enumerate(hours):
            if t is not None and row[h] is None:
                row[h] = t
    return out


def _to_c(value: Any, unit: Any) -> float | None:
    try:
        t = float(value)
    except (TypeError, ValueError):
        return None
    return (t - 32) * 5 / 9 if unit in ("°F", "F") else t


def hourly_means(samples: Iterable[tuple[datetime, float]], start: datetime, end: datetime) -> HourlyTemps:
    """Temperature per local hour from changes (a value holds until the next one)."""
    ordered = sorted(samples)
    out: HourlyTemps = {}
    hour = dt_util.as_local(start).replace(minute=0, second=0, microsecond=0)
    i, current = 0, None
    while hour < end:
        nxt = hour + timedelta(hours=1)
        values: list[float] = []
        while i < len(ordered) and ordered[i][0] < nxt:
            current = ordered[i][1]
            values.append(current)
            i += 1
        if not values and current is not None:
            values = [current]
        day = hour.date().isoformat()
        out.setdefault(day, [None] * 24)[hour.hour] = round(sum(values) / len(values), 2) if values else None
        hour = nxt
    return out


async def async_energy_per_hour(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> dict[datetime, float]:
    """kWh per hour from the recorder's long-term statistics of an energy counter (``change``)."""
    from homeassistant.components.recorder.statistics import statistics_during_period
    from homeassistant.helpers.recorder import get_instance

    stats = await get_instance(hass).async_add_executor_job(statistics_during_period, hass, start, end, {entity}, "hour", None, {"change"})
    out: dict[datetime, float] = {}
    for row in stats.get(entity, []):
        at: Any = row.get("start")
        change = row.get("change")
        if at is None or change is None:
            continue
        moment = at if isinstance(at, datetime) else dt_util.utc_from_timestamp(float(at))  # a float in newer HA
        out[moment] = max(float(change), 0.0)
    return out


async def async_temperature_per_hour(hass: HomeAssistant, entity: str | None, start: datetime, end: datetime) -> HourlyTemps:
    """Outdoor temperature per local hour: a sensor's state, or a weather entity's ``temperature``."""
    if not entity:
        return {}
    from homeassistant.components.recorder.history import get_significant_states
    from homeassistant.helpers.recorder import get_instance

    is_weather = entity.startswith("weather.")
    history = await get_instance(hass).async_add_executor_job(
        lambda: get_significant_states(
            hass, start, end, [entity], significant_changes_only=False, minimal_response=False, no_attributes=not is_weather
        )
    )
    samples: list[tuple[datetime, float]] = []
    for state in history.get(entity, []):
        attrs = getattr(state, "attributes", {}) or {}
        if is_weather:
            t = _to_c(attrs.get("temperature"), attrs.get("temperature_unit"))
        else:
            t = _to_c(getattr(state, "state", None), attrs.get("unit_of_measurement"))
        changed = getattr(state, "last_changed", None) or getattr(state, "last_updated", None)
        if t is not None and changed is not None:
            samples.append((changed, t))
    return hourly_means(samples, start, end)


async def async_hourly_forecast(hass: HomeAssistant, entity: str | None) -> HourlyTemps:
    """The hourly forecast of a weather entity (``weather.get_forecasts``); daily min/max when
    it has no hourly one; empty without a weather entity."""
    if not entity:
        return {}
    for kind in ("hourly", "daily"):
        try:
            response = await hass.services.async_call(
                "weather", "get_forecasts", {"entity_id": entity, "type": kind}, blocking=True, return_response=True
            )
        except Exception:  # this entity has no forecast of this kind
            continue
        per_entity: Any = (response or {}).get(entity) if isinstance(response, Mapping) else None
        items: Any = per_entity.get("forecast") if isinstance(per_entity, Mapping) else None
        state = hass.states.get(entity)
        unit = (state.attributes.get("temperature_unit") if state is not None else None) or "°C"
        out: HourlyTemps = {}
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, Mapping):
                continue
            at = dt_util.parse_datetime(str(item.get("datetime")))
            high = _to_c(item.get("temperature"), unit)
            if at is None or high is None:
                continue
            local = dt_util.as_local(at)
            if kind == "hourly":
                out.setdefault(local.date().isoformat(), [None] * 24)[local.hour] = high
            else:
                low = _to_c(item.get("templow"), unit)
                row = out.setdefault(local.date().isoformat(), [None] * 24)
                for h in range(24):  # a rough day curve: low at 05:00, high at 15:00
                    w = max(0.0, 1 - abs(h - 15) / 10)
                    row[h] = round(high * w + (low if low is not None else high) * (1 - w), 2)
        if out:
            return out
    return {}
