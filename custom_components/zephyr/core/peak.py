"""Quarter peak shaving for the Flemish capacity tariff (OPDRACHT-capaciteitstarief §2–§3, §10).

The grid operator bills the average of the last 12 monthly peaks; a monthly peak is the highest
average import over one clock quarter (:00, :15, :30, :45), at least 2.5 kW. Only import counts:
export later in the quarter does not take import away (§10.1).

``PeakShaver`` counts the import of the running quarter and the peak of the month, and gives the
controller a ceiling on the battery setpoint so that the quarter average stays under the target:

- target = the fixed target of the user, else the highest of 2.5 kW and the peak of the month so
  far (the meter's when known): only a new, higher monthly peak is avoided;
- it starts acting once the expected quarter average (import so far + the grid now for the rest)
  reaches the target − 0.1 kW, and keeps acting until the quarter ends (no flapping);
- allowed grid power for the rest of the quarter = (target × 0.25 h − import so far) / time left,
  aimed ``AIM_MARGIN_W`` lower; the battery setpoint may be at most allowed − house;
- once the quarter's budget is used up the quarter is missed (``exceeded``): the ceiling becomes
  grid 0 W, to keep the new peak as low as possible.

The backtest on Fluvius open data (§11) showed the largest gain in keeping charging from the
grid under the target; the same ceiling does that. Pure: the HA layer gives the wall-clock time
and the month.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Final

QUARTER_S: Final = 900.0
MIN_PEAK_KW: Final = 2.5
"""A monthly peak below this is billed as this; shaving lower brings nothing."""
ACT_MARGIN_KW: Final = 0.1
"""Start acting when the expected quarter average is within this of the target."""
AIM_MARGIN_W: Final = 100.0
"""Aim this far under the target (meter noise, the set's reaction time)."""
MIN_LEFT_S: Final = 10.0
"""Spread what is left over at least this long (the last seconds of a quarter)."""
MAX_GAP_S: Final = 120.0
"""A gap between two readings longer than this is not counted (P1 lost)."""
MONTHS_KEPT: Final = 13
EVENTS_KEPT: Final = 20


@dataclass(slots=True)
class QuarterResult:
    start: float
    """Wall-clock start (s since the epoch)."""
    avg_kw: float
    target_kw: float
    acted: bool
    shaved_kwh: float
    """Extra battery delivery (or less grid charging) the ceiling asked for this quarter."""
    reason: str | None = None
    """Why an exceeded quarter could not be held: ``empty`` or ``max_power``."""
    month: str | None = None

    @property
    def exceeded(self) -> bool:
        return self.acted and self.avg_kw > self.target_kw + 0.05

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "avg_kw": round(self.avg_kw, 3),
            "target_kw": round(self.target_kw, 2),
            "acted": self.acted,
            "shaved_kwh": round(self.shaved_kwh, 4),
            "exceeded": self.exceeded,
            "reason": self.reason if self.exceeded else None,
            "month": self.month,
        }


@dataclass
class PeakShaver:
    enabled: bool = False
    fixed_target_kw: float | None = None
    meter_month_peak_kw: float | None = None
    """The month peak the meter reports (``1-0:1.6.0``), when a sensor is chosen."""
    month: str | None = None
    month_peak_kw: float = 0.0
    """Own count: the highest quarter average of ``month``."""
    month_peak_at: float | None = None
    months: dict[str, float] = field(default_factory=dict)
    """Closed months: their peak (kW, own count or the meter's when higher)."""
    quarter_start: float | None = None
    energy_kwh: float = 0.0
    """Import of the running quarter."""
    acted: bool = False
    missed: bool = False
    shaved_kwh: float = 0.0
    _last: tuple[float, float] | None = None
    """(wall, grid W) of the last reading."""
    _ceiling_w: float | None = None
    _shaved_w: float = 0.0
    last: QuarterResult | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    """The quarters it acted in (newest last), for the log and the panel."""
    shaved_count: int = 0
    exceeded_count: int = 0
    """This month."""
    month_without_kw: float = 0.0
    """This month: the highest quarter average there would have been without shaving (import +
    what the battery delivered extra), for "piek bleef … in plaats van …" (§6, §10.7)."""
    limit_reason: str | None = None
    """Set by the engine while acting: ``empty`` (nothing to deliver) or ``max_power``."""

    # --- configuration ------------------------------------------------------------------------

    def configure(self, enabled: bool, fixed_target_kw: float | None) -> None:
        self.enabled = enabled
        self.fixed_target_kw = None if not fixed_target_kw else max(MIN_PEAK_KW, float(fixed_target_kw))
        if not enabled:
            self.acted = self.missed = False
            self._ceiling_w = None

    # --- counting ---------------------------------------------------------------------------

    @staticmethod
    def quarter_of(wall: float) -> float:
        return math.floor(wall / QUARTER_S) * QUARTER_S

    def observe(self, wall: float, month: str | None, grid_w: float) -> None:
        """A grid reading (W, + import) at wall-clock ``wall``. Counts the import since the last
        reading at the last value; closes the quarter (and the month) when a boundary passed."""
        self._count(wall, grid_w)
        if month is not None and month != self.month:
            self._new_month(month)

    def _count(self, wall: float, grid_w: float) -> None:
        last = self._last
        self._last = (wall, grid_w)
        if self.quarter_start is None:
            self.quarter_start = self.quarter_of(wall)
            return
        if last is None or wall <= last[0]:
            return
        start, value = last
        if wall - start > MAX_GAP_S:
            self._close_quarter_if(wall)
            return
        while start < wall:
            end = min(wall, self.quarter_start + QUARTER_S)
            self.energy_kwh += max(value, 0.0) * (end - start) / 3_600_000
            self.shaved_kwh += self._shaved_w * (end - start) / 3_600_000
            if end >= self.quarter_start + QUARTER_S:
                self._close_quarter()
            start = end

    def _close_quarter_if(self, wall: float) -> None:
        if self.quarter_start is not None and wall >= self.quarter_start + QUARTER_S:
            self._close_quarter()
            self.quarter_start = self.quarter_of(wall)

    def _close_quarter(self) -> None:
        assert self.quarter_start is not None
        avg = self.energy_kwh * 4
        result = QuarterResult(self.quarter_start, avg, self.target_kw(), self.acted, self.shaved_kwh, self.limit_reason, self.month)
        self.month_without_kw = max(self.month_without_kw, avg + self.shaved_kwh * 4)
        if avg > self.month_peak_kw:
            self.month_peak_kw, self.month_peak_at = avg, self.quarter_start
        if self.acted and self.enabled:
            self.events.append(result.as_dict())
            del self.events[:-EVENTS_KEPT]
            if result.exceeded:
                self.exceeded_count += 1
            else:
                self.shaved_count += 1
        self.last = result
        self.quarter_start += QUARTER_S
        self.energy_kwh = self.shaved_kwh = 0.0
        self.acted = self.missed = False
        self._ceiling_w = None
        self._shaved_w = 0.0
        self.limit_reason = None

    def _new_month(self, month: str) -> None:
        if self.month is not None:
            self.months[self.month] = round(max(self.month_peak_kw, self.meter_month_peak_kw or 0.0), 3)
            for old in sorted(self.months)[:-MONTHS_KEPT]:
                del self.months[old]
        self.month = month
        self.month_peak_kw, self.month_peak_at = 0.0, None
        self.meter_month_peak_kw = None
        self.shaved_count = self.exceeded_count = 0
        self.month_without_kw = 0.0

    # --- the target and the ceiling ------------------------------------------------------------

    def target_kw(self) -> float:
        if self.fixed_target_kw is not None:
            return self.fixed_target_kw
        return self.auto_target_kw()

    def auto_target_kw(self) -> float:
        """The automatic target: the month peak so far (the meter's when higher), at least 2.5 kW."""
        return max(MIN_PEAK_KW, self.month_peak_kw, self.meter_month_peak_kw or 0.0)

    def forecast_kw(self, wall: float, grid_w: float) -> float | None:
        """Expected average of the running quarter when the grid stays at ``grid_w``."""
        if self.quarter_start is None:
            return None
        left = max(0.0, self.quarter_start + QUARTER_S - wall)
        return (self.energy_kwh + max(grid_w, 0.0) * left / 3_600_000) * 4

    def ceiling(self, wall: float, grid_w: float, battery_w: float) -> float | None:
        """The highest battery setpoint (W, + charging) that keeps the quarter under the target;
        None: no limit now. ``grid_w``: the grid now (+ import); ``battery_w``: what the sets do now."""
        self._shaved_w = 0.0
        if not self.enabled or self.quarter_start is None:
            return None
        forecast = self.forecast_kw(wall, grid_w)
        target = self.target_kw()
        if forecast is None or (not self.acted and forecast < target - ACT_MARGIN_KW):
            self._ceiling_w = None
            return None
        self.acted = True
        left = max(MIN_LEFT_S, self.quarter_start + QUARTER_S - wall)
        budget_kwh = (target * 1000 - AIM_MARGIN_W) / 1000 * QUARTER_S / 3600 - self.energy_kwh
        if budget_kwh <= 0:
            self.missed = True
            allowed = 0.0
        else:
            allowed = budget_kwh * 3_600_000 / left
        house = grid_w - battery_w
        self._ceiling_w = allowed - house
        return self._ceiling_w

    def room_w(self, wall: float, grid_w: float) -> float | None:
        """W more the grid may give on average for the rest of this quarter under the target
        (SPEC-zephyr-control Z4); None: not enabled or no quarter yet."""
        if not self.enabled or self.quarter_start is None:
            return None
        left = max(MIN_LEFT_S, self.quarter_start + QUARTER_S - wall)
        budget_kwh = (self.target_kw() * 1000 - AIM_MARGIN_W) / 1000 * QUARTER_S / 3600 - self.energy_kwh
        return max(0.0, budget_kwh * 3_600_000 / left) - max(grid_w, 0.0)

    def applied(self, before_w: float, after_w: float) -> None:
        """The controller lowered its setpoint from ``before_w`` to ``after_w``: counted as shaved."""
        self._shaved_w = max(0.0, before_w - after_w)

    # --- state ------------------------------------------------------------------------------

    def view(self, wall: float | None = None, grid_w: float | None = None) -> dict[str, Any]:
        months = sorted(self.months.items())[-12:]
        current = max(self.month_peak_kw, self.meter_month_peak_kw or 0.0)
        billed = [max(MIN_PEAK_KW, kw) for _, kw in months[-11:]] + [max(MIN_PEAK_KW, current)]
        left = None if self.quarter_start is None or wall is None else max(0.0, self.quarter_start + QUARTER_S - wall)
        forecast = None if wall is None or grid_w is None else self.forecast_kw(wall, grid_w)
        return {
            "enabled": self.enabled,
            "target_kw": round(self.target_kw(), 2),
            "fixed_target_kw": self.fixed_target_kw,
            "quarter": {
                "start": self.quarter_start,
                "now_kw": round(self.energy_kwh * 4, 3),
                "forecast_kw": None if forecast is None else round(forecast, 3),
                "left_s": None if left is None else round(left),
                "acted": self.acted,
                "missed": self.missed,
                "ceiling_w": None if self._ceiling_w is None else round(self._ceiling_w),
            },
            "month": {
                "month": self.month,
                "peak_kw": round(current, 3),
                "own_peak_kw": round(self.month_peak_kw, 3),
                "meter_peak_kw": self.meter_month_peak_kw,
                "at": self.month_peak_at,
                "avg12_kw": round(sum(billed) / len(billed), 3),
                "shaved": self.shaved_count,
                "exceeded": self.exceeded_count,
                "without_kw": round(max(self.month_without_kw, current), 3),
            },
            "months": dict(months),
            "last": None if self.last is None else self.last.as_dict(),
            "events": list(self.events),
        }

    def dump(self) -> dict[str, Any]:
        return {
            "month": self.month,
            "month_peak_kw": self.month_peak_kw,
            "month_peak_at": self.month_peak_at,
            "months": dict(self.months),
            "events": list(self.events),
            "shaved_count": self.shaved_count,
            "exceeded_count": self.exceeded_count,
            "month_without_kw": self.month_without_kw,
        }

    def restore(self, data: dict[str, Any]) -> None:
        try:
            self.month = data.get("month") or None
            self.month_peak_kw = float(data.get("month_peak_kw") or 0.0)
            at = data.get("month_peak_at")
            self.month_peak_at = None if at is None else float(at)
            self.months = {str(k): float(v) for k, v in (data.get("months") or {}).items()}
            self.events = [e for e in data.get("events") or [] if isinstance(e, dict)][-EVENTS_KEPT:]
            self.shaved_count = int(data.get("shaved_count") or 0)
            self.exceeded_count = int(data.get("exceeded_count") or 0)
            self.month_without_kw = float(data.get("month_without_kw") or 0.0)
        except (TypeError, ValueError, AttributeError):
            self.month, self.month_peak_kw, self.month_peak_at, self.months = None, 0.0, None, {}


def panel_view(view: dict[str, Any], tariff: dict[str, Any]) -> dict[str, Any]:
    """OPDRACHT-capaciteitstarief §6/§10: what the card *Kwartierpiek* shows, from ``PeakShaver.view``.

    ``saving_eur_year``: the month's peak without shaving minus the real one (each at least
    2.5 kW) × the capacity tariff per month incl. VAT; ``failed``: the last exceeded quarter of
    this month with its cost per year."""
    per_month = float(tariff.get("eur_per_kw_month") or 0.0)
    month = view["month"]
    with_kw, without_kw = max(MIN_PEAK_KW, month["peak_kw"]), max(MIN_PEAK_KW, month["without_kw"])
    events = [e for e in view["events"] if e.get("month") == month["month"]]
    failed = next((e for e in reversed(events) if e.get("exceeded")), None)
    return {
        "enabled": view["enabled"],
        "target_kw": view["target_kw"],
        "fixed_target_kw": view["fixed_target_kw"],
        "quarter": {k: view["quarter"][k] for k in ("now_kw", "forecast_kw", "left_s", "acted", "missed")}
        | {"target_kw": view["target_kw"]},
        "month": {k: month[k] for k in ("month", "peak_kw", "at", "avg12_kw", "meter_peak_kw")},
        "shaved": {
            "count": month["shaved"],
            "without_kw": round(without_kw, 2),
            "with_kw": round(with_kw, 2),
            "saving_eur_year": round(max(without_kw - with_kw, 0.0) * per_month, 2),
        },
        "failed": None
        if failed is None
        else {
            "at": failed["start"],
            "peak_kw": failed["avg_kw"],
            "reason": failed.get("reason"),
            "cost_eur_year": round(max(failed["avg_kw"] - max(MIN_PEAK_KW, failed["target_kw"]), 0.0) * per_month, 2),
        },
        "exceeded": month["exceeded"],
        "tariff": tariff,
    }


def capacity_costs(view: dict[str, Any], eur_per_kw_month: float, year: int) -> dict[str, Any]:
    """The capacity tariff on the energy bill (OPDRACHT-capaciteitstarief, Bjorn 5-12: a line of
    its own). Per month: the average of the last 12 monthly peaks (each at least 2.5 kW; fewer
    months: the known ones; P5b §4) × the tariff per kW per month incl. VAT.

    ``eur``: this month; ``eur_no_battery``: with this month's peak as it would have been without
    shaving; ``year_eur``: the months of ``year`` so far (closed months with the peaks known then)."""
    months = sorted(view["months"].items())
    month = view["month"]
    current = (month["month"], max(MIN_PEAK_KW, month["peak_kw"]))
    without = (month["month"], max(MIN_PEAK_KW, month.get("without_kw", month["peak_kw"])))
    history = [(m, max(MIN_PEAK_KW, kw)) for m, kw in months if m != month["month"]]

    def average(upto: list[tuple[str, float]]) -> float:
        last = upto[-12:]
        return sum(kw for _, kw in last) / len(last)

    avg = average([*history, current])
    avg_without = average([*history, without])
    year_eur = 0.0
    prefix = f"{year:04d}-"
    for index, (m, _kw) in enumerate(history):
        if m.startswith(prefix):
            year_eur += average(history[: index + 1]) * eur_per_kw_month
    if str(current[0] or "").startswith(prefix):
        year_eur += avg * eur_per_kw_month
    return {
        "avg_kw": round(avg, 3),
        "eur": round(avg * eur_per_kw_month, 2),
        "eur_no_battery": round(avg_without * eur_per_kw_month, 2),
        "year_eur": round(year_eur, 2),
        "eur_per_kw_month": round(eur_per_kw_month, 4),
    }
