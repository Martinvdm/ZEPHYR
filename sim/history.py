"""Home Assistant history (CSV ``entity_id,state,last_changed``) as step functions.

Shared by ``tools/replay_opname.py`` and ``tools/backtest_loop.py``. The files stay on your own
machine (B18): never commit them.
"""

from __future__ import annotations

import bisect
import csv
import datetime as dt
from pathlib import Path

Series = tuple[list[float], list[float]]
"""(times in Unix seconds, values), sorted by time."""


def load_series(path: Path, entities: set[str]) -> dict[str, Series]:
    raw: dict[str, list[tuple[float, float]]] = {e: [] for e in entities}
    with path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            e = row["entity_id"]
            if e not in raw:
                continue
            try:
                v = float(row["state"])
            except ValueError:
                continue
            t = dt.datetime.fromisoformat(row["last_changed"].replace("Z", "+00:00")).timestamp()
            raw[e].append((t, v))
    out = {}
    for e, pts in raw.items():
        pts.sort()
        out[e] = ([p[0] for p in pts], [p[1] for p in pts])
    return out


def at(series: Series, t: float) -> float:
    """The value at Unix time ``t`` (the last one before it; 0 before the first)."""
    ts, vs = series
    i = bisect.bisect_right(ts, t) - 1
    return vs[i] if i >= 0 else 0.0
