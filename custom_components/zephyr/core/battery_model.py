"""One battery for planner and engine (scan #7): the engine's thresholds, in the planner's terms.

The planner counted with an ideal battery: every solar surplus stored, every demand delivered.
The engine does not:
- it starts charging from solar only when the surplus averages ``solar_start_power`` (250 W);
- it does not deliver below ``min_power`` (100 W) of demand.
On a cloudy winter day or a night with a small base load the plan therefore expected more solar
in the battery and more delivery than came, and the SOC ran behind the plan.

Per quarter the planner only knows the mean power. A hard cut on that mean is wrong both ways (a mean of
200 W hides peaks above 250 W, and a running charge carries on below it), so the share stored or
delivered rises linearly up to the threshold.

Closed-loop backtest, Bjorn 24-30-11 (2-12): neutral. The model gap left (about € 0.5 a week in
2027) is not the thresholds but zero-meter tracking: the loop imports and exports some 2 kWh a
week more than the model (≈ 13 W each way). So this is not used by the live planner yet
(``planner_runner``); ``tools/backtest_loop.py --thresholds`` measures it on other data (Peter's
slow meter and small loads first).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class _EngineSettings(Protocol):
    @property
    def min_power(self) -> int: ...
    @property
    def solar_start_power(self) -> int: ...


@dataclass(frozen=True, slots=True)
class Thresholds:
    min_power_kw: float = 0.0
    """Below this mean demand (kW) the battery does not deliver (N)."""
    solar_start_kw: float = 0.0
    """Below this mean solar surplus (kW) the battery does not store it (N, H)."""

    @classmethod
    def of(cls, settings: _EngineSettings) -> Thresholds:
        return cls(max(settings.min_power, 0) / 1000, max(settings.solar_start_power, 0) / 1000)

    def stored_share(self, surplus_kwh: float, hours: float) -> float:
        """Share of the surplus the engine stores: soft around the start power, since a quarter's
        mean hides peaks above it (and a running charge carries on below it)."""
        if self.solar_start_kw <= 0 or hours <= 0:
            return 1.0
        return min(surplus_kwh / hours / self.solar_start_kw, 1.0)

    def delivered_share(self, need_kwh: float, hours: float) -> float:
        """Share of the demand the engine delivers: soft around the minimum power."""
        if self.min_power_kw <= 0 or hours <= 0:
            return 1.0
        return min(need_kwh / hours / self.min_power_kw, 1.0)


NO_THRESHOLDS = Thresholds()
"""The ideal battery: stores every surplus, delivers every demand."""
