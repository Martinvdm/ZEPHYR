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
from .core.degree_days import (
    BASELINE_DAYS,
    COLD_DAY_DD,
    COOL,
    HEAT,
    KEEP_DAYS,
    MODES,
    daily_degree_days,
    day_mode,
    fit,
    hour_mode,
    keep_newest,
    modes_correction,
    split_day,
    spread_over_hours,
)
from .core.plan_check import consumer_check

if TYPE_CHECKING:
    from . import ZephyrRuntime

LEARN_DAYS: Final = 31
FIRST_RUN_S: Final = 120.0
"""After the start: the rest of the setup first (OPDRACHT-snelle-opstart)."""
FORECAST_EVERY: Final = timedelta(hours=1)
KEEP_EXPECTED: Final = 14
MODE_EVERY: Final = timedelta(minutes=5)
"""OPDRACHT-airco-koelgrens: the climate entity's mode is sampled this often (HA keeps its history ~10 days)."""
KEEP_MODE_HOURS: Final = 24 * 4
SETTLED_AFTER_DAYS: Final = 2
"""A day older than this keeps its split over the modes (its hour modes are gone by then)."""
IMPORT_DAYS: Final = 365
"""First start: the long-term statistics of the last year fill both datasets once."""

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
        self.hour_modes: dict[str, dict[str, dict[str, int]]] = {}
        """Per consumer id: local hour (``YYYY-MM-DDTHH``) → samples per mode (heat, cool, other)."""

    @property
    def enabled(self) -> bool:
        return bool(self.consumers)

    async def async_start(self) -> Callable[[], None]:
        stored = await self._store.async_load() or {}
        self.learned = dict(stored.get("learned") or {})
        self.expected = {k: dict(v) for k, v in (stored.get("expected") or {}).items()}
        self.last_learn = stored.get("last_learn")
        self.hour_modes = {k: {h: dict(c) for h, c in v.items()} for k, v in (stored.get("hour_modes") or {}).items()}
        unsubs = [
            async_call_later(self.hass, FIRST_RUN_S, self._on_first),
            async_track_time_interval(self.hass, self._on_mode, MODE_EVERY),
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

    @callback
    def _on_mode(self, _now: datetime) -> None:
        """Sample the mode of each air conditioner with a climate entity (heat, cool, other)."""
        key = dt_util.now().strftime("%Y-%m-%dT%H")
        for consumer in self.consumers:
            if not consumer.climate_entity:
                continue
            mode = climate_mode(self.hass.states.get(consumer.climate_entity))
            if mode is None:
                continue
            hours = self.hour_modes.setdefault(consumer.id, {})
            counts = hours.setdefault(key, {})
            counts[mode] = counts.get(mode, 0) + 1
            for old in sorted(hours)[:-KEEP_MODE_HOURS]:
                del hours[old]

    def can_cool(self, consumer: AircoConfig) -> bool:
        """An air conditioner whose climate entity offers ``cool`` (a heat pump here has none)."""
        if not consumer.climate_entity:
            return False
        state = self.hass.states.get(consumer.climate_entity)
        if state is None:
            return bool((self.learned.get(consumer.id) or {}).get("can_cool"))
        modes = state.attributes.get("hvac_modes") or []
        return COOL in modes or (state.state == COOL)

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
        return {"learned": self.learned, "expected": self.expected, "last_learn": self.last_learn, "hour_modes": self.hour_modes}

    # --- learning ------------------------------------------------------------------------

    async def _learn(self) -> None:
        today = dt_util.now().date()
        start = dt_util.start_of_local_day(today - timedelta(days=LEARN_DAYS))
        end = dt_util.start_of_local_day(today)
        for consumer in self.consumers:
            learned = self.learned.setdefault(consumer.id, {})
            cooling = self.can_cool(consumer)
            learned["can_cool"] = cooling
            if "modes" not in learned:
                _migrate(learned)  # before 0.8.x: one line, all heating
            if not learned.get("imported"):
                await self._import(consumer, learned, cooling)
            kwh_hours: dict[datetime, float] = {}
            for counter in consumer.energy_entities:  # a heat pump may have more counters: added up
                for at, kwh in (await async_energy_per_hour(self.hass, counter, start, end)).items():
                    kwh_hours[at] = kwh_hours.get(at, 0.0) + kwh
            temps = await async_temperature_per_hour(self.hass, consumer.outdoor_entity or self._weather(), start, end)
            per_day = _per_day(kwh_hours)
            dd = daily_degree_days(temps, consumer.heating_limit_c)
            cdd = daily_degree_days(temps, consumer.cooling_limit_c, cooling=True)
            days = {d: (dd[d], per_day[d]) for d in sorted(per_day) if d in dd}
            learned["days"] = {d: [round(x, 3), round(k, 3)] for d, (x, k) in days.items()}
            learned["weather"] = {d: [dd[d], cdd.get(d, 0.0)] for d in sorted(dd)}
            learned["source"] = "outdoor_entity" if consumer.outdoor_entity else "weather"
            self._learn_modes(consumer, learned, kwh_hours, dd, cdd, cooling, today)
            # The fields of before: the heating line (the panel and the planner of before read these).
            heat = learned["modes"][HEAT]
            learned["fit"] = heat.get("fit") or fit({}).as_dict()
            learned["shape"] = heat.get("shape") or _shape(kwh_hours)
        self.last_learn = dt_util.utcnow().isoformat(timespec="seconds")

    def _learn_modes(
        self,
        consumer: AircoConfig,
        learned: dict[str, Any],
        kwh_hours: Mapping[datetime, float],
        dd: Mapping[str, float],
        cdd: Mapping[str, float],
        cooling: bool,
        today: Any,
    ) -> None:
        """Split each day over heating and cooling, keep a dataset per mode and fit a line per mode."""
        modes: dict[str, dict[str, Any]] = learned["modes"]
        settled_before = (today - timedelta(days=SETTLED_AFTER_DAYS)).isoformat()
        hour_modes = self.hour_modes.get(consumer.id, {})
        by_day: dict[str, list[tuple[float, str | None, int]]] = {}
        for at, kwh in sorted(kwh_hours.items()):
            local = dt_util.as_local(at)
            by_day.setdefault(local.date().isoformat(), []).append(
                (kwh, hour_mode(hour_modes.get(local.strftime("%Y-%m-%dT%H"), {})), local.hour)
            )
        shape_sum = {m: [0.0] * 24 for m in MODES}
        shape_days: dict[str, set[str]] = {m: set() for m in MODES}
        for day, hours in by_day.items():
            if len(hours) < 20 or day not in dd:
                continue
            x_heat, x_cool = dd[day], cdd.get(day, 0.0)
            parts = split_day([(k, m) for k, m, _ in hours], x_heat, x_cool, cooling)
            fallback = day_mode(x_heat, x_cool, cooling)
            for kwh, mode, hour in hours:
                target = mode if mode in MODES and (mode != COOL or cooling) else fallback
                shape_sum[target][hour] += kwh
                shape_days[target].add(day)
            known = any(m in MODES for _, m, _ in hours)
            stored = any(day in (modes[m].get("days") or {}) for m in MODES)
            if stored and day < settled_before and not known:
                continue  # its split was made with the hour modes, which are gone now
            for mode in MODES:
                dataset = modes[mode].setdefault("days", {})
                kwh_mode, hours_mode = parts.get(mode, (0.0, 0))
                if mode in parts and (kwh_mode > 0.001 or mode == fallback):
                    dataset[day] = [round(x_heat if mode == HEAT else x_cool, 3), kwh_mode, hours_mode]
                else:
                    dataset.pop(day, None)
        for mode in MODES:
            entry = modes[mode]
            entry["days"] = keep_newest(entry.get("days") or {}, KEEP_DAYS)
            if shape_days[mode]:
                n = len(shape_days[mode])
                entry["shape"] = [round(v / n, 4) for v in shape_sum[mode]]
            usable = {d: (float(v[0]), float(v[1])) for d, v in entry["days"].items()}
            if mode == COOL and not cooling:
                entry["fit"] = None
                continue
            result = fit(usable, window=len(usable) or 1).as_dict()
            entry["fit"] = result
            if result["active"]:
                entry["learned_at"] = today.isoformat()
                entry["first"] = min(entry["days"]) if entry["days"] else None
                entry["last"] = max(entry["days"]) if entry["days"] else None

    async def _import(self, consumer: AircoConfig, learned: dict[str, Any], cooling: bool) -> None:
        """Once: the long-term statistics of the last year (energy and an outdoor sensor) fill both
        datasets, a day by its degree days (no hour modes that far back)."""
        learned["imported"] = True
        entity = consumer.outdoor_entity
        if not entity or not entity.startswith("sensor."):
            return  # a weather entity has no long-term statistics
        today = dt_util.now().date()
        start = dt_util.start_of_local_day(today - timedelta(days=IMPORT_DAYS))
        end = dt_util.start_of_local_day(today - timedelta(days=LEARN_DAYS))
        try:
            temps = await async_temperature_stats_per_hour(self.hass, entity, start, end)
            kwh_hours: dict[datetime, float] = {}
            for counter in consumer.energy_entities:
                for at, kwh in (await async_energy_per_hour(self.hass, counter, start, end)).items():
                    kwh_hours[at] = kwh_hours.get(at, 0.0) + kwh
        except Exception:  # an old recorder or no statistics: learn as it comes
            LOGGER.debug("Import of the statistics for %s failed", consumer.id, exc_info=True)
            return
        per_day = _per_day(kwh_hours)
        dd = daily_degree_days(temps, consumer.heating_limit_c)
        cdd = daily_degree_days(temps, consumer.cooling_limit_c, cooling=True)
        found = {HEAT: 0, COOL: 0}
        for day, kwh in per_day.items():
            x_heat, x_cool = dd.get(day), cdd.get(day, 0.0)
            if x_heat is None:
                continue
            if cooling and x_cool > COLD_DAY_DD and x_cool >= x_heat:
                mode, x = COOL, x_cool
            elif x_heat > COLD_DAY_DD:
                mode, x = HEAT, x_heat
            else:
                continue  # a mild day: not clear what it did
            dataset = learned["modes"][mode].setdefault("days", {})
            dataset.setdefault(day, [round(x, 3), kwh, 0])
            found[mode] += 1
        for mode in MODES:
            learned["modes"][mode]["days"] = keep_newest(learned["modes"][mode].get("days") or {}, KEEP_DAYS)
        learned["import"] = {"days_heat": found[HEAT], "days_cool": found[COOL], "at": today.isoformat()}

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
            cdd = daily_degree_days(temps, consumer.cooling_limit_c, cooling=True) if self.can_cool(consumer) else {}
            out: dict[str, Any] = {"degree_days": {d: dd[d] for d in sorted(dd) if d >= today.isoformat()}}
            if cdd:
                out["cooling_degree_days"] = {d: cdd[d] for d in sorted(cdd) if d >= today.isoformat()}
            kwh = {
                d: v for d in out["degree_days"] if (v := day_forecast(learned or {}, out["degree_days"][d], cdd.get(d, 0.0))) is not None
            }
            if kwh:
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
            forecast = self.forecast.get(consumer.id) or {}
            dd = forecast.get("degree_days", {}).get(day)
            if dd is None:
                continue
            cdd = (forecast.get("cooling_degree_days") or {}).get(day, 0.0)
            deltas = mode_deltas(learned, float(dd), float(cdd))
            if deltas is None:
                continue
            used = True
            target = hours if consumer.not_from_battery else house_hours
            if consumer.not_from_battery:
                baseline += recent_kwh(learned)
            for mode, delta in deltas.items():
                delta_day += delta
                shape = ((learned.get("modes") or {}).get(mode) or {}).get("shape") or learned.get("shape") or []
                for h, kwh in enumerate(spread_over_hours(delta, shape)):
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
        modes = learned.get("modes") or {}
        per_mode = {}
        for mode in MODES:
            entry = modes.get(mode) or {}
            mf = entry.get("fit") or {}
            if mode == COOL and not learned.get("can_cool"):
                continue
            per_mode[mode] = {
                "kwh_per_degree_day": mf.get("kwh_per_degree_day"),
                "standby_w": mf.get("standby_w"),
                "days": mf.get("cold_days"),
                "needed_days": mf.get("needed_days"),
                "active": mf.get("active"),
                "reason": mf.get("reason"),
                "first": entry.get("first"),
                "last": entry.get("last"),
            }
        return {
            # OPDRACHT-airco-koelgrens: per mode (heat, cool); the fields below are heating, as before.
            "modes": per_mode,
            "can_cool": bool(learned.get("can_cool")),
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
            learned = self.learned.get(consumer.id) or {}
            shape = learned.get("shape") or []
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
                    "cooling_limit_c": c.cooling_limit_c,
                    "can_cool": self.can_cool(c),
                    "mode_hours": len(self.hour_modes.get(c.id, {})),
                    "outdoor": "sensor" if c.outdoor_entity else "weather",
                    "learned": self.learned.get(c.id),
                    "forecast": self.forecast.get(c.id),
                    "expected": self.expected.get(c.id),
                }
                for c in self.consumers
            },
        }


# --- heating and cooling apart (OPDRACHT-airco-koelgrens) ---------------------------------


def climate_mode(state: Any) -> str | None:
    """The mode of a climate entity now: what it does (``hvac_action``), else its mode."""
    if state is None or state.state in ("unavailable", "unknown"):
        return None
    action = state.attributes.get("hvac_action")
    if action == "heating":
        return HEAT
    if action == "cooling":
        return COOL
    if state.state in (HEAT, COOL):
        return str(state.state)
    if state.state in ("dry", "fan_only", "off"):
        return "other"
    return None  # heat_cool/auto without an action: the day decides


def _migrate(learned: dict[str, Any]) -> None:
    """The one line of before was heating: its days fill the heating dataset."""
    days = learned.get("days") or {}
    learned["modes"] = {
        HEAT: {"days": {d: [float(v[0]), float(v[1]), 0] for d, v in days.items() if len(v) >= 2}, "shape": learned.get("shape")},
        COOL: {"days": {}},
    }


def _mean_recent(learned: Mapping[str, Any], index: int) -> float:
    weather = learned.get("weather") or {}
    recent = [float(v[index]) for _, v in sorted(weather.items())[-BASELINE_DAYS:] if len(v) > index]
    return sum(recent) / len(recent) if recent else 0.0


def recent_kwh(learned: Mapping[str, Any]) -> float:
    """Mean kWh per day over the last ``BASELINE_DAYS`` calendar days (both modes)."""
    days = learned.get("days") or {}
    recent = [float(v[1]) for _, v in sorted(days.items())[-BASELINE_DAYS:]]
    return sum(recent) / len(recent) if recent else 0.0


def mode_deltas(learned: Mapping[str, Any], dd_day: float, cdd_day: float) -> dict[str, float] | None:
    """Per mode the kWh more (or less) than the profiles expect: a × (the day − the mean of the
    last 14 calendar days), heating with degree days, cooling with cooling degree days."""
    modes = learned.get("modes")
    if not modes:  # before the split (only a heating line)
        modes = {HEAT: {"fit": learned.get("fit") or {}}}
    parts: list[tuple[Mapping[str, Any], float, float]] = []
    order: list[str] = []
    for mode, index, x in ((HEAT, 0, dd_day), (COOL, 1, cdd_day)):
        f = (modes.get(mode) or {}).get("fit") or {}
        if f.get("active"):
            parts.append((f, _mean_recent(learned, index) if learned.get("weather") else _mean_days(learned), x))
            order.append(mode)
    result = modes_correction(parts, recent_kwh(learned))
    if result is None:
        return None
    return {order[int(i)]: v for i, v in result.items()}


def _mean_days(learned: Mapping[str, Any]) -> float:
    days = learned.get("days") or {}
    recent = [float(v[0]) for _, v in sorted(days.items())[-BASELINE_DAYS:]]
    return sum(recent) / len(recent) if recent else 0.0


def day_forecast(learned: Mapping[str, Any], dd: float, cdd: float) -> float | None:
    """kWh on a day: a_heat × degree days + a_cool × cooling degree days + the standby of the day's
    mode; None without an active line."""
    modes = learned.get("modes") or {HEAT: {"fit": learned.get("fit") or {}}}
    heat = (modes.get(HEAT) or {}).get("fit") or {}
    cool = (modes.get(COOL) or {}).get("fit") or {}
    if not heat.get("active") and not cool.get("active"):
        return None
    total = 0.0
    if heat.get("active"):
        total += float(heat["kwh_per_degree_day"]) * dd
    if cool.get("active"):
        total += float(cool["kwh_per_degree_day"]) * cdd
    standby_of = cool if cdd > dd and cool.get("active") else heat if heat.get("active") else cool
    total += float(standby_of.get("standby_kwh") or 0.0)
    return round(max(0.0, total), 3)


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


async def async_temperature_stats_per_hour(hass: HomeAssistant, entity: str, start: datetime, end: datetime) -> HourlyTemps:
    """Outdoor temperature per local hour from a sensor's long-term statistics (``mean``)."""
    from homeassistant.components.recorder.statistics import statistics_during_period
    from homeassistant.helpers.recorder import get_instance

    stats = await get_instance(hass).async_add_executor_job(statistics_during_period, hass, start, end, {entity}, "hour", None, {"mean"})
    state = hass.states.get(entity)
    unit = state.attributes.get("unit_of_measurement") if state is not None else None
    out: HourlyTemps = {}
    for row in stats.get(entity, []):
        at: Any = row.get("start")
        t = _to_c(row.get("mean"), unit)
        if at is None or t is None:
            continue
        local = dt_util.as_local(at if isinstance(at, datetime) else dt_util.utc_from_timestamp(float(at)))
        out.setdefault(local.date().isoformat(), [None] * 24)[local.hour] = round(t, 2)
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
