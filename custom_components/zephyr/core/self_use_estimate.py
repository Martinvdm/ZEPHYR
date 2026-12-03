"""The set's own constant use, estimated from the daily energy balance (OPDRACHT-herstart-standby §3).

The set itself, its packs and the BMS use energy all day, also in standby. The set's power
counters do not see it (they count what flows in and out, not what the set uses itself), and a
measurement of an hour is far below the 1 % SOC step. Over a day it shows: the battery's energy
ends lower than charged × η_in − delivered ÷ η_out says, by the same amount on a day of charging
and on a day of delivering.

Per complete day: ``drain`` = expected change − measured change (kWh). The median over the last
valid days, as W, bounded to 0–60 W. Valid: a complete day (no quarters missing), a known SOC at
both ends, and a drain within 0–``MAX_W`` × 24 h (a day outside that has a cause of its own).

Pure Python.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable, Mapping
from typing import Any, Final

MAX_W: Final = 60.0
"""Upper bound of the estimate: a strange day must not drive the plan."""
MIN_DAYS: Final = 3
"""Valid days needed before the estimate is used (else 0 W)."""
DAYS: Final = 7
"""The estimate is the median over at most this many most recent valid days."""
MIN_QUARTERS: Final = 92
"""A day with fewer stored quarters has gaps (a DST day has 92 or 100)."""
SOC_STEP_KWH_SHARE: Final = 0.01
"""The SOC is known in steps of 1 %: each end of the day can be off by up to one step."""


def estimate(balance: Iterable[Mapping[str, Any]], capacity_kwh: float | None) -> dict[str, Any]:
    """``estimated_w`` (None below ``MIN_DAYS`` valid days) and the days behind it."""
    days: list[dict[str, Any]] = []
    for day in balance:
        raw = day.get("difference_raw_kwh")
        quarters = int(day.get("quarters") or 0)
        if raw is None or quarters < MIN_QUARTERS:
            continue
        hours = quarters / 4
        drain = float(raw)
        valid = 0.0 <= drain <= MAX_W * hours / 1000
        days.append({"day": day["day"], "drain_kwh": round(drain, 3), "w": round(drain * 1000 / hours, 1), "valid": valid})
    used = [d for d in days if d["valid"]][-DAYS:]
    estimated = None
    if len(used) >= MIN_DAYS:
        estimated = round(min(max(statistics.median(d["w"] for d in used), 0.0), MAX_W), 1)
    step = None if not capacity_kwh else round(2 * SOC_STEP_KWH_SHARE * capacity_kwh, 3)
    return {"estimated_w": estimated, "days_used": len(used), "soc_step_kwh": step, "days": days[-14:]}
