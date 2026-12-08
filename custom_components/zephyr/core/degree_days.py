"""Use of a large consumer against the outdoor temperature (OPDRACHT-verbruikers-temperatuur).

The house profile is a mean over ±2 weeks. A heat pump or an air conditioner that heats uses
far more on a cold day: after a cold snap the planner counts too little for days, after a mild
spell too much. The outdoor temperature of tomorrow is well known, so the use per day follows it:

- **effective temperature** per hour: ``0.7 × T(hour) + 0.3 × mean of the 24 hours before``
  (the house is slow);
- **degree days** per day: Σ over the hours of max(0, heating limit − T_eff) / 24;
- **a straight line** kWh/day = a × degree days + b over the last 14–30 days (least squares,
  points more than 3σ off removed, then fitted again): ``a`` kWh per degree day, ``b`` the
  standby use (≥ 0);
- **active** only from ``MIN_DAYS`` days with more than 1 degree day and enough spread;
- **forecast**: a × expected degree days + b; spread over the hours by the consumer's own hourly
  profile (its own control, night setback and the slow house decide when it runs, not the hour's
  temperature).

Pure Python.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

DEFAULT_HEATING_LIMIT_C: Final = 16.0
DEFAULT_COOLING_LIMIT_C: Final = 22.0
"""OPDRACHT-airco-koelgrens: above this outdoor temperature an air conditioner cools (18–28 °C)."""
HEAT: Final = "heat"
COOL: Final = "cool"
MODES: Final = (HEAT, COOL)
KEEP_DAYS: Final = 60
"""Per mode the newest days with use are kept, however old: the winter's days stay all summer."""
NOW_WEIGHT: Final = 0.7
MIN_DAYS: Final = 10
"""Days with more than ``COLD_DAY_DD`` degree days before the line is used."""
COLD_DAY_DD: Final = 1.0
MIN_SPREAD_DD: Final = 2.0
"""The cold days must span at least this many degree days (else the slope is guesswork)."""
WINDOW_DAYS: Final = 30
OUTLIER_SIGMA: Final = 3.0
MIN_HOURS: Final = 20
"""A day needs this many hours with a temperature."""


def effective(hourly: Sequence[float | None]) -> list[float | None]:
    """T_eff per hour: 0.7 × the hour + 0.3 × the mean of the (known) 24 hours before.

    Without hours before (the start of the series) T_eff is the hour itself."""
    out: list[float | None] = []
    for i, t in enumerate(hourly):
        if t is None:
            out.append(None)
            continue
        before = [x for x in hourly[max(0, i - 24) : i] if x is not None]
        out.append(t if not before else NOW_WEIGHT * t + (1 - NOW_WEIGHT) * sum(before) / len(before))
    return out


def degree_days(t_eff: Sequence[float | None], heating_limit_c: float = DEFAULT_HEATING_LIMIT_C, *, cooling: bool = False) -> float | None:
    """Degree days of one day from its hourly T_eff; None with fewer than ``MIN_HOURS`` hours.

    ``cooling``: cooling degree days, Σ max(0, T_eff − limit) / 24 (the mirror image).
    Missing hours are filled with the mean of the known ones (Σ scaled to 24 hours)."""
    known = [t for t in t_eff if t is not None]
    if len(known) < MIN_HOURS:
        return None
    sign = -1.0 if cooling else 1.0
    total = sum(max(0.0, sign * (heating_limit_c - t)) for t in known)
    return total / len(known)  # = Σ/24 over 24 hours


def daily_degree_days(
    hourly: Mapping[str, Sequence[float | None]], heating_limit_c: float = DEFAULT_HEATING_LIMIT_C, *, cooling: bool = False
) -> dict[str, float]:
    """Degree days per day (ISO date → dd) from 24 hourly temperatures per day; ``cooling`` with
    the cooling limit as ``heating_limit_c``: cooling degree days.

    T_eff looks back over the day before, so the days are taken in order as one series."""
    days = sorted(hourly)
    series: list[float | None] = []
    for day in days:
        hours = list(hourly[day])[:24]
        series.extend(hours + [None] * (24 - len(hours)))
    t_eff = effective(series)
    out: dict[str, float] = {}
    for i, day in enumerate(days):
        dd = degree_days(t_eff[i * 24 : (i + 1) * 24], heating_limit_c, cooling=cooling)
        if dd is not None:
            out[day] = round(dd, 3)
    return out


@dataclass(frozen=True, slots=True)
class Fit:
    kwh_per_degree_day: float
    standby_kwh: float
    """kWh per day at 0 degree days (``b``)."""
    days: int
    """Days in the fit (after removing outliers)."""
    cold_days: int
    """Days with more than ``COLD_DAY_DD`` degree days."""
    active: bool
    reason: str | None
    """Why not active: ``too_few_cold_days``, ``too_little_spread`` or ``no_slope``."""
    removed: tuple[str, ...] = ()

    def forecast(self, dd: float) -> float:
        return max(0.0, self.kwh_per_degree_day * dd + self.standby_kwh)

    def as_dict(self) -> dict[str, Any]:
        return {
            "kwh_per_degree_day": round(self.kwh_per_degree_day, 3),
            "standby_kwh": round(self.standby_kwh, 3),
            "standby_w": round(self.standby_kwh * 1000 / 24, 1),
            "days": self.days,
            "cold_days": self.cold_days,
            "needed_days": MIN_DAYS,
            "active": self.active,
            "reason": self.reason,
            "removed": list(self.removed),
        }


def _line(points: Sequence[tuple[float, float]]) -> tuple[float, float] | None:
    n = len(points)
    if n < 2:
        return None
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    if sxx <= 0:
        return None
    a = sum((x - mx) * (y - my) for x, y in points) / sxx
    return a, my - a * mx


def fit(days: Mapping[str, tuple[float, float]], window: int = WINDOW_DAYS) -> Fit:
    """The line kWh/day = a × dd + b over the last ``window`` days: ``days`` maps a date to
    (degree days, kWh). Points more than 3σ off are removed once. b is kept ≥ 0 (then a through
    the points with b = 0)."""
    recent = dict(sorted(days.items())[-window:])
    points = [(dd, kwh) for dd, kwh in recent.values()]
    line = _line(points)
    removed: list[str] = []
    if line is not None and len(points) > 4:
        a, b = line
        residuals = {day: kwh - (a * dd + b) for day, (dd, kwh) in recent.items()}
        sigma = statistics.pstdev(residuals.values())
        if sigma > 0:
            removed = [day for day, r in residuals.items() if abs(r) > OUTLIER_SIGMA * sigma]
            if removed:
                recent = {d: v for d, v in recent.items() if d not in removed}
                points = list(recent.values())
                line = _line(points)
    cold = [dd for dd, _ in recent.values() if dd > COLD_DAY_DD]
    if line is None:
        return Fit(0.0, 0.0, len(recent), len(cold), False, "too_few_cold_days", tuple(removed))
    a, b = line
    if b < 0:
        sxx = sum(dd * dd for dd, _ in points)
        a, b = (sum(dd * kwh for dd, kwh in points) / sxx if sxx > 0 else 0.0), 0.0
    reason = None
    if len(cold) < MIN_DAYS:
        reason = "too_few_cold_days"
    elif max(cold) - min(cold) < MIN_SPREAD_DD:
        reason = "too_little_spread"
    elif a <= 0 or math.isnan(a):
        reason = "no_slope"
    return Fit(a, b, len(recent), len(cold), reason is None, reason, tuple(removed))


def spread_over_hours(total_kwh: float, shape: Sequence[float]) -> list[float]:
    """``total_kwh`` over the hours by the consumer's own hourly profile ``shape`` (any scale);
    an empty or all-zero shape spreads evenly."""
    weights = [max(0.0, w) for w in shape] or [1.0] * 24
    s = sum(weights)
    if s <= 0:
        weights, s = [1.0] * len(weights), float(len(weights))
    return [total_kwh * w / s for w in weights]


BASELINE_DAYS: Final = 14
"""The house profile is a mean over ±2 weeks: the forecast corrects against the same days."""
MAX_DELTA_SHARE: Final = 2.0
"""The correction is at most twice the consumer's mean day (a wrong forecast must not drive the plan)."""


def day_correction(fit_info: Mapping[str, Any], days: Mapping[str, Sequence[float]], dd_day: float) -> float | None:
    """kWh more (or less) than the profiles expect on a day with ``dd_day`` degree days.

    The profiles already hold the mean use of the last ``BASELINE_DAYS`` days, so the correction
    is a × (``dd_day`` − their mean degree days). ``days`` maps a date to (dd, kWh) as learned.
    None when the line is not active or there are no recent days."""
    if not fit_info.get("active"):
        return None
    recent = [v for _, v in sorted(days.items())[-BASELINE_DAYS:]]
    if not recent:
        return None
    mean_dd = sum(float(v[0]) for v in recent) / len(recent)
    mean_kwh = sum(float(v[1]) for v in recent) / len(recent)
    delta = float(fit_info["kwh_per_degree_day"]) * (dd_day - mean_dd)
    bound = MAX_DELTA_SHARE * max(mean_kwh, 0.0)
    return max(-mean_kwh, min(delta, bound))  # never below no use at all


def baseline_kwh(days: Mapping[str, Sequence[float]]) -> float:
    """Mean kWh per day of the last ``BASELINE_DAYS`` learned days."""
    recent = [v for _, v in sorted(days.items())[-BASELINE_DAYS:]]
    return sum(float(v[1]) for v in recent) / len(recent) if recent else 0.0


# --- heating and cooling apart (OPDRACHT-airco-koelgrens) -----------------------------------


def hour_mode(counts: Mapping[str, int]) -> str | None:
    """The mode of an hour from samples of the climate entity: ``heat``, ``cool``, ``other`` (dry,
    fan, off) or None (nothing known: the day's mode decides)."""
    heat, cool, other = counts.get(HEAT, 0), counts.get(COOL, 0), counts.get("other", 0)
    if heat == cool == other == 0:
        return None
    if heat or cool:
        return HEAT if heat >= cool else COOL
    return "other"


def day_mode(dd: float, cdd: float, cooling: bool) -> str:
    """The mode of a day without known hours: cooling when it has more cooling than heating degree days."""
    return COOL if cooling and cdd > dd else HEAT


def split_day(hours: Sequence[tuple[float, str | None]], dd: float, cdd: float, cooling: bool) -> dict[str, tuple[float, int]]:
    """A day's use over the modes: ``hours`` holds (kWh, mode of the hour or None) per hour. An hour
    heating or cooling goes to that mode; an hour without a known mode or in another mode (dry, fan,
    off: the standby) to the day's mode. Returns mode → (kWh, hours in that mode)."""
    fallback = day_mode(dd, cdd, cooling)
    out: dict[str, list[float]] = {}
    for kwh, mode in hours:
        target = mode if mode in MODES and (mode != COOL or cooling) else fallback
        part = out.setdefault(target, [0.0, 0])
        part[0] += kwh
        if mode in MODES:
            part[1] += 1
    return {m: (round(v[0], 3), int(v[1])) for m, v in out.items()}


KEEP_MILD_DAYS: Final = 20
"""Per mode also the newest days at or under ``COLD_DAY_DD`` (they hold the standby)."""


def keep_newest(days: Mapping[str, Sequence[float]], keep: int = KEEP_DAYS, keep_mild: int = KEEP_MILD_DAYS) -> dict[str, list[float]]:
    """A mode's dataset kept small: the newest ``keep`` days above ``COLD_DAY_DD`` (however old: a
    summer of mild days does not push the winter out) and the newest ``keep_mild`` other days."""
    ordered = sorted(days.items())
    cold = [(d, v) for d, v in ordered if v and float(v[0]) > COLD_DAY_DD][-keep:]
    mild = [(d, v) for d, v in ordered if not v or float(v[0]) <= COLD_DAY_DD][-keep_mild:]
    return {d: list(v) for d, v in sorted(cold + mild)}


def modes_correction(parts: Sequence[tuple[Mapping[str, Any], float, float]], mean_kwh: float) -> dict[str, float] | None:
    """kWh more (or less) per mode on a day than the profiles expect: per mode (fit, mean degree days
    of the last ``BASELINE_DAYS`` calendar days, degree days of the day) a × (day − mean) when its
    line is active. Bounded as ``day_correction`` over the sum. None without an active line."""
    deltas: dict[int, float] = {}
    for i, (fit_info, mean_x, x_day) in enumerate(parts):
        if fit_info.get("active"):
            deltas[i] = float(fit_info["kwh_per_degree_day"]) * (x_day - mean_x)
    if not deltas:
        return None
    total = sum(deltas.values())
    bound = MAX_DELTA_SHARE * max(mean_kwh, 0.0)
    bounded = max(-mean_kwh, min(total, bound))
    scale = bounded / total if abs(total) > 1e-9 else 0.0
    return {str(i): d * scale for i, d in deltas.items()}
