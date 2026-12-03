"""The set's own constant use, estimated from the daily energy balance (OPDRACHT-herstart-standby §3).

The set itself, its packs and the BMS use energy all day, also in standby. The set's power
counters do not see it, and a measurement of an hour is far below the 1 % SOC step. Over days
it shows: the battery's energy ends lower than charged × η_in − delivered ÷ η_out says.

Part of that is not a loss but drift of the BMS's SOC, which it sets right at a full charge
(Bjorn 3-12: 86 → 100 % with ±0.5 kWh, a day of −0.87 kWh after +0.90 and +0.73). Only over a
period with a full charge in it do the drift and its correction cancel out, so:

- per complete day ``drain`` = expected − measured change (kWh), negative days included;
- the mean over the last ``DAYS`` such days, as W, bounded to 0–``MAX_W``;
- only when those days hold at least ``MIN_DAYS`` days and a full charge.

A day outside ±``MAX_W`` × 24 h has a cause of its own and does not count.

Pure Python.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Final

MAX_W: Final = 60.0
"""Bound of the estimate, and of a day's drain either way: a strange day must not drive the plan."""
MIN_DAYS: Final = 3
"""Valid days needed before the estimate is used (else 0 W)."""
DAYS: Final = 7
"""The estimate is the mean over at most this many most recent valid days."""
MIN_QUARTERS: Final = 92
"""A day with fewer stored quarters has gaps (a DST day has 92 or 100)."""
SOC_STEP_KWH_SHARE: Final = 0.01
"""The SOC is known in steps of 1 %: each end of the day can be off by up to one step."""


def estimate(balance: Iterable[Mapping[str, Any]], capacity_kwh: float | None) -> dict[str, Any]:
    """``estimated_w`` (None without ``MIN_DAYS`` valid days with a full charge) and the days behind it."""
    days: list[dict[str, Any]] = []
    for day in balance:
        raw = day.get("difference_raw_kwh")
        quarters = int(day.get("quarters") or 0)
        if raw is None or quarters < MIN_QUARTERS:
            continue
        hours = quarters / 4
        drain = float(raw)
        valid = abs(drain) <= MAX_W * hours / 1000
        days.append(
            {
                "day": day["day"],
                "drain_kwh": round(drain, 3),
                "w": round(drain * 1000 / hours, 1),
                "hours": hours,
                "full": bool(day.get("full")),
                "valid": valid,
            }
        )
    used = [d for d in days if d["valid"]][-DAYS:]
    full = any(d["full"] for d in used)
    estimated = None
    if len(used) >= MIN_DAYS and full:
        mean = sum(d["drain_kwh"] for d in used) * 1000 / sum(d["hours"] for d in used)
        estimated = round(min(max(mean, 0.0), MAX_W), 1)
    step = None if not capacity_kwh else round(2 * SOC_STEP_KWH_SHARE * capacity_kwh, 3)
    reason = None
    if estimated is None:
        reason = "too_few_days" if len(used) < MIN_DAYS else "no_full_charge"
    return {
        "estimated_w": estimated,
        "days_used": len(used),
        "full_in_days": full,
        "reason": reason,
        "soc_step_kwh": step,
        "days": days[-14:],
    }
