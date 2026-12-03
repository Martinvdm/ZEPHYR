"""The set's own constant use (OPDRACHT-herstart-standby §3, correction §3.4).

The set itself, its packs and the BMS use energy all day, also in standby. The set's power
counters do not see it, and an hour's use is far below the 1 % SOC step. Over days it shows:
the battery's energy ends lower than charged × η_in − delivered ÷ η_out says.

Much of that daily gap is drift of the packs' SOC, which the BMS sets right when the battery is
full or empty (3-12: 86 → 100 % with ±0.5 kWh; +0.90, +0.73, then −0.87 kWh). So:

1. **Between anchors** (``method: anchors``): an anchor is a quarter in which the battery became
   full (SOC ≥ max − 1) or empty (SOC ≤ min + 1). Between two anchors of the same kind at least
   24 h apart: drain = energy in − energy out − SOC change. The median over the last 5 such
   periods, from 3 on.
2. **Else over days** (``method: days``): the sum over at least 3 consecutive complete days, so
   most of the drift falls away.
3. Bounded to 0–``MAX_W``; a new value more than ``DAMP_W`` from the previous one moves halfway.

Addition §3.5 (one strange first day drove the estimate to 39 W):

- impossible days do not count: the first day with data, and a day whose drain is above
  ``MAX_W`` (both a break in the run of days);
- anchors come first, also with 1 or 2 periods: within ``AGREE_W`` of the days' estimate the
  mean of both, else the lower one (rather too little than too much);
- the first estimate goes in step by step too: from 0, halfway, and up by at most ``DAMP_W`` a day.

Pure Python.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, Final

MAX_W: Final = 60.0
"""Bound of the estimate: a strange period must not drive the plan."""
MIN_PERIODS: Final = 3
PERIODS: Final = 5
MIN_PERIOD_H: Final = 24.0
MIN_DAYS: Final = 3
DAYS: Final = 7
MIN_QUARTERS: Final = 92
"""A day with fewer stored quarters has gaps (a DST day has 92 or 100)."""
MAX_GAP: Final = timedelta(minutes=30)
"""A period or day with a longer hole in the cost log does not count."""
DAMP_W: Final = 15.0
"""A new estimate this far from the previous one moves only halfway (§3.4.4); also the most it rises a day (§3.5.3)."""
AGREE_W: Final = 10.0
"""§3.5.2: anchors and days this close: the mean of both; further apart: the lower."""


def anchor_periods(
    records: Sequence[Mapping[str, Any]], capacity_kwh: float | None, eta_in: float, eta_out: float, min_soc: float, max_soc: float
) -> list[dict[str, Any]]:
    """Periods between two anchors of the same kind (full or empty), at least ``MIN_PERIOD_H`` long."""
    if not capacity_kwh:
        return []
    out: list[dict[str, Any]] = []
    last: dict[str, dict[str, Any]] = {}
    state: str | None = None
    energy = 0.0  # Σ (charged × η_in − delivered ÷ η_out) since the start
    previous_at: datetime | None = None
    gap_since: dict[str, bool] = {}
    for record in records:
        at = datetime.fromisoformat(record["start"])
        if previous_at is not None and at - previous_at > MAX_GAP:
            gap_since = {kind: True for kind in last}
        previous_at = at
        energy += float(record.get("charge_kwh") or 0.0) * eta_in - float(record.get("discharge_kwh") or 0.0) / eta_out
        soc = record.get("soc")
        if soc is None:
            continue
        soc = float(soc)
        kind = "full" if soc >= max_soc - 1 else "empty" if soc <= min_soc + 1 else None
        if kind is not None and kind != state:
            anchor: dict[str, Any] = {"at": at + timedelta(minutes=15), "soc": soc, "energy": energy}
            before = last.get(kind)
            if before is not None and not gap_since.get(kind):
                hours = (anchor["at"] - before["at"]).total_seconds() / 3600
                if hours >= MIN_PERIOD_H:
                    drain = (anchor["energy"] - before["energy"]) - (anchor["soc"] - before["soc"]) / 100 * capacity_kwh
                    out.append(
                        {
                            "kind": kind,
                            "start": before["at"].isoformat(),
                            "end": anchor["at"].isoformat(),
                            "hours": round(hours, 1),
                            "drain_kwh": round(drain, 3),
                            "w": round(drain * 1000 / hours, 1),
                        }
                    )
            last[kind] = anchor
            gap_since[kind] = False
        state = kind
    return out


def estimate(
    balance: Iterable[Mapping[str, Any]],
    periods: Sequence[Mapping[str, Any]] = (),
    previous_w: float | None = None,
    *,
    first_day: str | None = None,
    previous_day: str | None = None,
    today: str | None = None,
) -> dict[str, Any]:
    """``estimated_w`` and how (``method``: anchors, days, both or none), with what is behind it.

    ``first_day``: the first day with data (it never counts). ``previous_day``/``today`` (ISO
    dates): when ``previous_w`` was set, for the rise of at most ``DAMP_W`` a day."""
    days: list[dict[str, Any]] = []
    for d in balance:
        if d.get("difference_raw_kwh") is None or int(d.get("quarters") or 0) < MIN_QUARTERS:
            continue
        hours = int(d["quarters"]) / 4
        drain = round(float(d["difference_raw_kwh"]), 3)
        why = "first_day" if d["day"] == first_day else "outlier" if abs(drain) > MAX_W * hours / 1000 else None
        day: dict[str, Any] = {"day": d["day"], "drain_kwh": drain, "hours": hours, "recalibrated": bool(d.get("recalibrated"))}
        day["used"] = why is None
        if why:
            day["why"] = why
        days.append(day)
    used_periods = list(periods)[-PERIODS:]
    anchors_w = statistics.median(float(p["w"]) for p in used_periods) if used_periods else None
    run = _consecutive_tail(days)[-DAYS:]
    days_w = sum(d["drain_kwh"] for d in run) * 1000 / sum(d["hours"] for d in run) if len(run) >= MIN_DAYS else None
    raw: float | None = None
    method = "none"
    if anchors_w is not None and (len(used_periods) >= MIN_PERIODS or days_w is None):
        raw, method = anchors_w, "anchors"
    elif anchors_w is not None and days_w is not None:
        # §3.5.2: one or two periods between anchors still come first.
        raw = (anchors_w + days_w) / 2 if abs(anchors_w - days_w) <= AGREE_W else min(anchors_w, days_w)
        method = "both"
    elif days_w is not None:
        raw, method = days_w, "days"
    estimated = None
    if raw is not None:
        estimated = min(max(raw, 0.0), MAX_W)
        before = previous_w or 0.0  # §3.5.3: the first estimate starts from 0 as well
        if abs(estimated - before) > DAMP_W:
            estimated = (estimated + before) / 2
        if estimated > before:
            estimated = min(estimated, before + DAMP_W * _days_between(previous_day, today))
        estimated = round(estimated, 1)
    return {
        "estimated_w": estimated,
        "method": method,
        "raw_w": None if raw is None else round(raw, 1),
        "anchors_w": None if anchors_w is None else round(anchors_w, 1),
        "days_w": None if days_w is None else round(days_w, 1),
        "periods": [dict(p) for p in used_periods],
        "days": days[-14:],
        "reason": None if estimated is not None else ("too_few_periods_and_days"),
    }


def _days_between(previous_day: str | None, today: str | None) -> int:
    """Days since the previous estimate; 1 without dates (the first estimate, or a test)."""
    if previous_day is None or today is None:
        return 1
    return max((datetime.fromisoformat(today) - datetime.fromisoformat(previous_day)).days, 0)


def _consecutive_tail(days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The last run of calendar days without a missing day; a day that does not count breaks it."""
    run: list[dict[str, Any]] = []
    for day in days:
        if not day["used"]:
            run = []
            continue
        if run and datetime.fromisoformat(day["day"]) - datetime.fromisoformat(run[-1]["day"]) != timedelta(days=1):
            run = []
        run.append(day)
    return run
