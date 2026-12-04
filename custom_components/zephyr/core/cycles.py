"""Charge cycles per set (OPDRACHT-sensoren-pack-cycli §2).

A cycle is the usable capacity delivered once: delivered kWh ÷ (capacity × (max_SOC − min_SOC)),
counted from the installation of ZEPHYR, plus what the set had before (``offset``, from the
user). Another integration may count otherwise (charged + delivered ÷ 2, or on the full
capacity): small differences are normal.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Cycles:
    delivered_kwh: float
    usable_kwh: float
    offset: float

    @property
    def value(self) -> float | None:
        if self.usable_kwh <= 0:
            return None
        return self.offset + self.delivered_kwh / self.usable_kwh


def set_cycles(delivered_kwh: float | None, capacity_kwh: float, min_soc: float, max_soc: float, offset: float = 0.0) -> Cycles | None:
    """The cycles of one set; None without a counter or a capacity."""
    if delivered_kwh is None or capacity_kwh <= 0 or max_soc <= min_soc:
        return None
    return Cycles(delivered_kwh, capacity_kwh * (max_soc - min_soc) / 100, max(0.0, offset))


def total_cycles(sets: Sequence[Cycles]) -> Cycles | None:
    """The whole battery: weighted by the usable capacity of each set."""
    usable = sum(c.usable_kwh for c in sets)
    if not sets or usable <= 0:
        return None
    offset = sum(c.offset * c.usable_kwh for c in sets) / usable
    return Cycles(sum(c.delivered_kwh for c in sets), usable, offset)
