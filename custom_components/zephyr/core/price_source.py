"""Is a price sensor the bare market price? (IDEE-prijsbron-automatisch)

ZEPHYR adds markup, energy tax and VAT itself, so its price source must be the bare day-ahead
price per kWh. Integrations differ in how they name and configure that, so the check is on the
content: the sensor's prices of a day next to EnergyZero's bare prices of the same hours.

* equal within ``SAME_EUR``: bare;
* about 1.21 × as high: includes VAT;
* about 100 × as high: in cents;
* systematically higher by a fixed amount: includes a markup or energy tax.

Pure Python.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from statistics import median
from typing import Final

BARE: Final = "bare"
VAT: Final = "vat"
CENTS: Final = "cents"
MARKUP: Final = "markup"
DIFFERENT: Final = "different"
UNKNOWN: Final = "unknown"
"""Too few hours to compare (no EnergyZero, or no overlap)."""

SAME_EUR: Final = 0.005
"""€/kWh: median difference that still counts as the same price (rounding, other source)."""
MIN_HOURS: Final = 6
VAT_RANGE: Final = (1.15, 1.27)
CENTS_RANGE: Final = (80.0, 120.0)


@dataclass(frozen=True, slots=True)
class Verdict:
    status: str
    hours: int
    median_diff: float | None = None
    """€/kWh, sensor − reference."""
    median_ratio: float | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "hours": self.hours,
            "median_diff": None if self.median_diff is None else round(self.median_diff, 4),
            "median_ratio": None if self.median_ratio is None else round(self.median_ratio, 3),
        }


def hourly(slots: Iterable[tuple[datetime, float]]) -> dict[datetime, float]:
    """Mean per whole hour (UTC start) of prices per quarter or per hour."""
    sums: dict[datetime, list[float]] = {}
    for start, price in slots:
        key = start.replace(minute=0, second=0, microsecond=0)
        sums.setdefault(key, []).append(price)
    return {k: sum(v) / len(v) for k, v in sums.items()}


def resolution_minutes(starts: Iterable[datetime]) -> int | None:
    """15 or 60 from the step between the starts of one day (None: not known)."""
    ordered = sorted(set(starts))
    steps = [(b - a).total_seconds() / 60 for a, b in itertools.pairwise(ordered)]
    if not steps:
        return None
    step = median(steps)
    return 15 if step <= 20 else 60 if step <= 70 else None


def classify(sensor: Mapping[datetime, float], reference: Mapping[datetime, float]) -> Verdict:
    """``sensor`` and ``reference``: €/kWh per hour (UTC start); the reference is bare."""
    hours = sorted(set(sensor) & set(reference))
    if len(hours) < MIN_HOURS:
        return Verdict(UNKNOWN, len(hours))
    diffs = [sensor[h] - reference[h] for h in hours]
    ratios = [sensor[h] / reference[h] for h in hours if abs(reference[h]) >= 0.02]
    diff = median(diffs)
    ratio = median(ratios) if len(ratios) >= MIN_HOURS // 2 else None
    if abs(diff) <= SAME_EUR:
        return Verdict(BARE, len(hours), diff, ratio)
    if ratio is not None and CENTS_RANGE[0] <= ratio <= CENTS_RANGE[1]:
        return Verdict(CENTS, len(hours), diff, ratio)
    if ratio is not None and VAT_RANGE[0] <= ratio <= VAT_RANGE[1]:
        # VAT scales with the price; a fixed markup does not. Check the spread of the ratio.
        spread = [abs(r - ratio) for r in ratios]
        if median(spread) <= 0.03:
            return Verdict(VAT, len(hours), diff, ratio)
    if diff > SAME_EUR:
        return Verdict(MARKUP, len(hours), diff, ratio)
    return Verdict(DIFFERENT, len(hours), diff, ratio)
