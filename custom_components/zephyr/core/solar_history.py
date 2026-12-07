"""Daily solar forecast next to the real production (B31, B32).

Each evening ZEPHYR stores the forecast for the next day (half-hour values,
with the lower and upper estimate when the source gives them). Every hour it
stores the production counter, from which the production per hour follows.
Over weeks this is the yardstick for learning the forecast's bias per hour and
its spread (``SPEC-planner.md`` §12.4); the data cannot be recovered later,
so it starts before the planner needs it.

Pure Python: the Home Assistant side passes states in and stores the dict.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Any

KEEP_DAYS = 400


COUNTER_EPS_KWH = 0.0005
"""Rounding of a counter: a reading this close counts as the same."""
MAX_HOUR_KWH = 30.0
"""More than this in an hour after a counter started again is no hour of solar (a total of several
counters of which one started again): the hour counts 0."""


@dataclass(frozen=True, slots=True)
class ForecastPeriod:
    start: str
    """ISO time with offset."""
    estimate: float
    """Mean power in kW over the period."""
    estimate10: float | None
    estimate90: float | None


def _num(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def parse_detailed_forecast(items: Any) -> list[ForecastPeriod]:
    """Solcast ``detailedForecast`` / ``detailedHourly``: period_start, pv_estimate (kW), pv_estimate10, pv_estimate90.

    ``period_start`` may be a datetime (live state attribute) or an ISO string.
    Entries that cannot be read are skipped.
    """
    if not isinstance(items, Iterable) or isinstance(items, (str, bytes, Mapping)):
        return []
    out: list[ForecastPeriod] = []
    for item in items:
        if not isinstance(item, Mapping):
            continue
        start = item.get("period_start")
        if isinstance(start, dt.datetime):
            start = start.isoformat()
        estimate = _num(item.get("pv_estimate"))
        if not isinstance(start, str) or estimate is None:
            continue
        out.append(ForecastPeriod(start, estimate, _num(item.get("pv_estimate10")), _num(item.get("pv_estimate90"))))
    return out


STEP_MINUTES = (15, 30, 60)
"""The usual step of a forecast is one of these; the median step is rounded to the nearest."""


def common_step_hours(starts: Iterable[dt.datetime]) -> float:
    """The usual step between period starts (the median, as 15/30/60 min); 0.5 h with fewer than two.

    Issue #394: Forecast.Solar starts its day at sunrise (e.g. 08:37) and ends at sunset, so the
    smallest step (08:37 → 09:00) is not the period length of the other hours.
    """
    ordered = sorted(starts)
    steps = sorted((b - a).total_seconds() / 3600 for a, b in pairwise(ordered) if b > a)
    if not steps:
        return 0.5
    median = steps[len(steps) // 2]
    return min((m / 60 for m in STEP_MINUTES), key=lambda h: abs(h - median))


def period_lengths(starts: list[dt.datetime]) -> list[float]:
    """Per period its own length in hours: up to the next start, at most the usual step; the last
    one the usual step. The planner (``solar_per_quarter``) and the day total use the same."""
    step = common_step_hours(starts)
    out = []
    for i, start in enumerate(starts):
        nxt = starts[i + 1] if i + 1 < len(starts) else None
        length = step if nxt is None else min((nxt - start).total_seconds() / 3600, step)
        out.append(max(length, 1 / 60))
    return out


def bin_wh_hours(wh_hours: Mapping[str, Any], *, period_end: bool = False) -> dict[str, float]:
    """Wh per period start (UTC ISO), the periods aligned to the usual step and summed per step.

    ``period_end``: a key is the end of its period (Forecast.Solar: the value at a time is the
    energy since the previous key, so sunrise carries 0 Wh and sunset the last part; notes.md).
    Two sources (an east and a west roof) then add up per hour even when their sunrise differs.
    """
    items = sorted((dt.datetime.fromisoformat(k), wh) for k, v in wh_hours.items() if (wh := _num(v)) is not None)
    if not items:
        return {}
    step = dt.timedelta(hours=common_step_hours([t for t, _ in items]))
    out: dict[str, float] = {}
    for at, wh in items:
        anchor = (at - dt.timedelta(microseconds=1) if period_end else at).astimezone(dt.UTC)
        epoch = dt.datetime(1970, 1, 1, tzinfo=dt.UTC)
        start = epoch + ((anchor - epoch) // step) * step
        key = start.isoformat()
        out[key] = out.get(key, 0.0) + wh
    return out


def periods_from_wh_hours(wh_hours: Mapping[str, float]) -> list[ForecastPeriod]:
    """The Energy dashboard's forecast (``wh_hours``: start → Wh in that period) as periods in kW,
    each period with its own length (``period_lengths``), so Σ kW × length = Σ Wh / 1000."""
    items = sorted((dt.datetime.fromisoformat(k), float(v)) for k, v in wh_hours.items() if v is not None)
    if not items:
        return []
    lengths = period_lengths([t for t, _ in items])
    return [ForecastPeriod(start.isoformat(), wh / 1000 / hours, None, None) for (start, wh), hours in zip(items, lengths, strict=True)]


def forecast_lengths(periods: list[ForecastPeriod]) -> list[float]:
    """``period_lengths`` of forecast periods (in the order given)."""
    return period_lengths([dt.datetime.fromisoformat(p.start) for p in periods])


def energy_kwh(value: float, unit: str | None) -> float | None:
    """A production counter in kWh (Wh and MWh are converted)."""
    factor = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}.get(unit or "kWh")
    return None if factor is None else value * factor


@dataclass(slots=True)
class SolarHistory:
    days: dict[str, dict[str, Any]] = field(default_factory=dict)
    """Per local date (YYYY-MM-DD): ``forecast`` and ``counter`` (hour → counter reading in kWh)."""

    # --- recording ------------------------------------------------------

    def record_forecast(self, day: str, captured_at: str, source: str, periods: list[ForecastPeriod]) -> bool:
        """Day-ahead forecast for ``day``. Returns False when there is nothing to store."""
        if not periods:
            return False
        periods = sorted(periods, key=lambda p: dt.datetime.fromisoformat(p.start))
        lengths = forecast_lengths(periods)
        hours = common_step_hours(dt.datetime.fromisoformat(p.start) for p in periods)
        total = sum(p.estimate * h for p, h in zip(periods, lengths, strict=True))
        low = [p.estimate10 for p in periods]
        high = [p.estimate90 for p in periods]
        entry = self.days.setdefault(day, {})
        entry["forecast"] = {
            "captured_at": captured_at,
            "source": source,
            "period_hours": hours,
            "total_kwh": round(total, 3),
            "total10_kwh": round(sum(v * h for v, h in zip(low, lengths, strict=True) if v is not None), 3)
            if all(v is not None for v in low)
            else None,
            "total90_kwh": round(sum(v * h for v, h in zip(high, lengths, strict=True) if v is not None), 3)
            if all(v is not None for v in high)
            else None,
            "periods": [[p.start, p.estimate, p.estimate10, p.estimate90] for p in periods],
        }
        self._prune(day)
        return True

    def record_counter(self, day: str, hour: int, kwh: float) -> None:
        """Production counter at the start of ``hour`` (0–23) on ``day``. The first reading per hour counts."""
        counter = self.days.setdefault(day, {}).setdefault("counter", {})
        counter.setdefault(str(hour), round(kwh, 4))
        self._prune(day)

    def _prune(self, newest: str) -> None:
        limit = (dt.date.fromisoformat(newest) - dt.timedelta(days=KEEP_DAYS)).isoformat()
        for day in [d for d in self.days if d < limit]:
            del self.days[day]

    # --- reading --------------------------------------------------------

    def production_per_hour(self, day: str) -> dict[int, float]:
        """kWh per hour of ``day``, from consecutive counter readings (the next day's 0:00 closes hour 23).

        A drop (OPDRACHT-zonteller-dagreset): when the next reading is back at the old value or
        above, the low reading was a glitch and is left out. Otherwise the counter started again
        (a counter of today, an inverter resetting at night): the hour counts the new reading,
        from 0, when that is a plausible hour; else 0 (a total of several counters of which one
        started again).
        """
        readings = {int(h): v for h, v in self.days.get(day, {}).get("counter", {}).items()}
        next_day = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
        midnight = self.days.get(next_day, {}).get("counter", {}).get("0")
        if midnight is not None:
            readings[24] = midnight
        out: dict[int, float] = {}
        known = sorted(h for h in readings if 0 <= h <= 24)
        for i, hour in enumerate(known[1:], start=1):
            before = readings[known[i - 1]]
            after = readings[known[i + 1]] if i + 1 < len(known) else None
            if readings[hour] < before - COUNTER_EPS_KWH and after is not None and after >= before - COUNTER_EPS_KWH:
                readings[hour] = before  # a glitch: as if this reading was the one before
        for start, end in pairwise(known):
            delta = readings[end] - readings[start]
            if delta < -COUNTER_EPS_KWH:
                hours = end - start
                delta = readings[end] if readings[end] <= MAX_HOUR_KWH * hours else 0.0
            delta = max(delta, 0.0)
            # A missing reading in between (HA restart, unknown): spread the step evenly.
            for hour in range(start, end):
                out[hour] = round(delta / (end - start), 4)
        return out

    def summary(self, last: int = 30) -> list[dict[str, Any]]:
        """Per day: forecast (mid, low, high) and the real production, newest last."""
        rows = []
        for day in sorted(self.days)[-last:]:
            forecast = self.days[day].get("forecast") or {}
            hourly = self.production_per_hour(day)
            rows.append(
                {
                    "day": day,
                    "forecast_kwh": forecast.get("total_kwh"),
                    "forecast10_kwh": forecast.get("total10_kwh"),
                    "forecast90_kwh": forecast.get("total90_kwh"),
                    "actual_kwh": round(sum(hourly.values()), 3) if len(hourly) == 24 else None,
                    "hours_measured": len(hourly),
                }
            )
        return rows

    # --- storage ----------------------------------------------------------

    def as_dict(self) -> dict[str, Any]:
        return {"days": self.days}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> SolarHistory:
        days = (data or {}).get("days")
        return cls(days=dict(days) if isinstance(days, Mapping) else {})
