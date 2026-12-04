"""Which phase a set is on, from its jumps (OPDRACHT-sets-naam-fase §5).

With power per phase from the P1 meter: every clear jump of a set (≥ 300 W between two reports)
should show on one phase as about the same change (±30 %) while the other two hardly move
(< 30 % of the jump). Counted per set and phase; a suggestion once one phase has ≥ 80 % of at
least 10 clear jumps. Never filled in automatically: the user confirms it in the panel.

Pure Python, no Home Assistant.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from statistics import median
from typing import Any

PHASES = ("L1", "L2", "L3")
MIN_JUMP_W = 300.0
MATCH = 0.3
"""The phase changes by the jump ± this part; the others by less than this part of it."""
SETTLE_S = 8.0
"""The phases are read up to this long after the report that showed the jump (the meter lags)."""
ALONE_S = 10.0
"""Another set jumping this close makes a jump unclear."""
MIN_JUMPS = 10
SHARE = 0.8
KEEP_S = 60.0


@dataclass(slots=True)
class _Pending:
    key: str
    before_at: float
    at: float
    jump: float


@dataclass(slots=True)
class _Count:
    total: int = 0
    hits: dict[str, int] = field(default_factory=lambda: dict.fromkeys(PHASES, 0))


class PhaseSuggest:
    def __init__(self) -> None:
        self._phases: deque[tuple[float, tuple[float, float, float]]] = deque()
        self._last: dict[str, tuple[float, float]] = {}
        self._pending: list[_Pending] = []
        self._jumps: deque[tuple[float, str]] = deque(maxlen=50)
        self.counts: dict[str, _Count] = {}

    def phases(self, now: float, watts: list[float | None]) -> None:
        """Power per phase (W, + import) from the P1 meter."""
        if len(watts) < 3 or any(w is None for w in watts[:3]):
            return
        self._phases.append((now, (float(watts[0] or 0.0), float(watts[1] or 0.0), float(watts[2] or 0.0))))
        while self._phases and now - self._phases[0][0] > KEEP_S:
            self._phases.popleft()
        self._evaluate(now)

    def report(self, key: str, now: float, power: float) -> None:
        """A new report of a set: its AC power (W, + charging)."""
        last = self._last.get(key)
        self._last[key] = (now, power)
        if last is None or now - last[0] > 30:
            return
        jump = power - last[1]
        if abs(jump) >= MIN_JUMP_W:
            self._pending.append(_Pending(key, last[0], now, jump))
            self._jumps.append((now, key))

    def _value_at(self, at: float) -> tuple[float, float, float] | None:
        found = None
        for t, w in self._phases:
            if t > at:
                break
            found = w
        return found

    def _evaluate(self, now: float) -> None:
        keep: list[_Pending] = []
        for p in self._pending:
            if now - p.at < SETTLE_S:
                keep.append(p)
                continue
            if now - p.at > KEEP_S:
                continue
            others = any(k != p.key and abs(t - p.at) <= ALONE_S for t, k in self._jumps)
            before = self._value_at(p.before_at)
            after = [w for t, w in self._phases if p.at <= t <= p.at + SETTLE_S]
            if others or before is None or not after:
                continue
            settled = [median(w[i] for w in after) for i in range(3)]
            deltas = [settled[i] - before[i] for i in range(3)]
            match = [i for i in range(3) if abs(deltas[i] - p.jump) <= MATCH * abs(p.jump)]
            calm = [i for i in range(3) if abs(deltas[i]) < MATCH * abs(p.jump)]
            if len(match) == 1 and len(calm) == 2:
                count = self.counts.setdefault(p.key, _Count())
                count.total += 1
                count.hits[PHASES[match[0]]] += 1
        self._pending = keep

    def suggestion(self, key: str) -> dict[str, Any] | None:
        count = self.counts.get(key)
        if count is None or count.total < MIN_JUMPS:
            return None
        phase, hits = max(count.hits.items(), key=lambda item: item[1])
        if hits < SHARE * count.total:
            return None
        return {"phase": phase, "hits": hits, "total": count.total}

    def view(self) -> dict[str, Any]:
        return {key: {"total": c.total, **c.hits, "suggestion": self.suggestion(key)} for key, c in self.counts.items()}

    def as_dict(self) -> dict[str, Any]:
        return {key: {"total": c.total, "hits": dict(c.hits)} for key, c in self.counts.items()}

    def restore(self, data: Any) -> None:
        if not isinstance(data, dict):
            return
        for key, raw in data.items():
            if isinstance(raw, dict):
                hits = raw.get("hits") or {}
                self.counts[str(key)] = _Count(int(raw.get("total") or 0), {p: int(hits.get(p) or 0) for p in PHASES})
