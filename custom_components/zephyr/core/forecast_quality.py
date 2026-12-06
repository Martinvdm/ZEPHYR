"""How good a price forecast is, beyond the mean error (OPDRACHT-prijsverwachting-dyntarnl-rangorde).

* **Kind of price** (§2.1): a source may give the bare market price, the price with energy tax
  (excl. or incl. VAT) or the market price with VAT. ``price_kind`` tells it from published
  quarters next to the known market price; ``to_market`` turns a value back into the market price.
* **Fixed offset** (§2.1.3): the median error of a run's first day lies within ±0.005 of a known
  part (energy tax incl./excl. VAT, VAT on the market price) and ≥ 90 % of the quarters err the
  same way: ``suspect_offset``.
* **Order** (§2.2): within a day the planner needs the order of the quarters, between days the
  level. Per whole day: ``rank_corr`` (Spearman), ``cheap_hit`` / ``dear_hit`` (share of the 8
  cheapest / dearest real quarters in the forecast's 8), ``level_bias`` and ``spread_error``.
* **Band** (§2.3): ``band_scale`` widens the band around the forecast so that 80 % of the real
  prices fall inside (1–4).
* **Choice** (§2.4): ``choose_source`` by offset, order, level, then mean error.

Pure Python.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import median
from typing import Any, Final

KINDS: Final = ("market", "with_tax", "with_tax_vat", "market_vat")
"""``market``: bare; ``with_tax``: + energy tax excl. VAT; ``with_tax_vat``: + energy tax incl. VAT
(no VAT on the market part); ``market_vat``: market × (1 + VAT)."""
OFFSET_TOLERANCE: Final = 0.005
"""€/kWh around a known part."""
RATIO_TOLERANCE: Final = 0.01
SAME_SIGN: Final = 0.9
MIN_PUBLISHED: Final = 4
"""Published quarters next to a known market price before the kind is decided from them."""
TOP: Final = 8
"""Quarters for ``cheap_hit`` / ``dear_hit``: 2 hours of charging or delivering at 2.4 kW (±5 kWh)."""
BAND_TARGET: Final = 0.8
BAND_MAX: Final = 4.0
BAND_MIN_DAYS: Final = 7
"""Days with data before the band is scaled."""
CHOICE_MIN_DAYS: Final = 14
RANK_CLOSE: Final = 0.05


def parts(energy_tax: float, vat: float) -> dict[str, float]:
    """The known parts of an all-in price that can sneak into a "bare" price (€/kWh)."""
    return {"energy_tax_incl_vat": energy_tax * (1 + vat), "energy_tax": energy_tax}


def to_market(value: float, kind: str, energy_tax: float, vat: float) -> float:
    """``value`` of ``kind`` back to the bare market price."""
    if kind == "with_tax":
        return value - energy_tax
    if kind == "with_tax_vat":
        return value - energy_tax * (1 + vat)
    if kind == "market_vat":
        return value / (1 + vat)
    return value


def price_kind(pairs: Sequence[tuple[float, float]], energy_tax: float, vat: float) -> tuple[str, dict[str, Any]] | None:
    """The kind of the source's price from (source value, known market price) of the same quarters.

    None with fewer than ``MIN_PUBLISHED`` pairs or when no kind fits (then nothing is changed)."""
    if len(pairs) < MIN_PUBLISHED:
        return None
    diffs = [v - m for v, m in pairs]
    offset = median(diffs)
    how: dict[str, Any] = {"how": "published", "quarters": len(pairs), "median_offset": round(offset, 5)}
    if abs(offset) <= OFFSET_TOLERANCE:
        return "market", how
    if abs(offset - energy_tax) <= OFFSET_TOLERANCE:
        return "with_tax", how
    if abs(offset - energy_tax * (1 + vat)) <= OFFSET_TOLERANCE:
        return "with_tax_vat", how
    ratios = [v / m for v, m in pairs if abs(m) > 0.02]
    if ratios and abs(median(ratios) - (1 + vat)) <= RATIO_TOLERANCE:
        return "market_vat", {**how, "median_ratio": round(median(ratios), 4)}
    return None


def suspect_offset(errors: Sequence[tuple[float, float]], energy_tax: float, vat: float) -> dict[str, Any] | None:
    """A fixed offset of a known part in (forecast, real) of one run's first day; None when not."""
    if len(errors) < MIN_PUBLISHED:
        return None
    diffs = [f - r for f, r in errors]
    mid = median(diffs)
    positive = sum(1 for d in diffs if d > 0) / len(diffs)
    same = max(positive, 1 - positive)
    if same < SAME_SIGN:
        return None
    for name, amount in parts(energy_tax, vat).items():
        for sign in (1, -1):
            if abs(mid - sign * amount) <= OFFSET_TOLERANCE:
                return {"amount": round(mid, 4), "part": name if sign > 0 else f"minus_{name}", "same_sign": round(same, 3)}
    ratios = [f / r for f, r in errors if abs(r) > 0.02]
    if ratios and abs(median(ratios) - (1 + vat)) <= RATIO_TOLERANCE:
        return {"amount": round(mid, 4), "part": "vat_on_market", "same_sign": round(same, 3)}
    return None


# --- order within a day -------------------------------------------------------------------------


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2
        i = j + 1
    return ranks


def spearman(a: Sequence[float], b: Sequence[float]) -> float | None:
    if len(a) != len(b) or len(a) < 3:
        return None
    ra, rb = _ranks(a), _ranks(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb, strict=True))
    va = sum((x - ma) ** 2 for x in ra)
    vb = sum((y - mb) ** 2 for y in rb)
    if va <= 0 or vb <= 0:
        return None
    return float(cov / (va * vb) ** 0.5)


def _top(values: Sequence[float], k: int, dear: bool) -> set[int]:
    order = sorted(range(len(values)), key=lambda i: (-values[i] if dear else values[i], i))
    return set(order[:k])


def day_metrics(forecast: Sequence[float], real: Sequence[float], top: int = TOP) -> dict[str, float | None]:
    """Order and level of one whole day (the quarters in the same order in both lists)."""
    k = min(top, len(real))
    cheap = _top(real, k, False)
    dear = _top(real, k, True)
    n = len(real)
    return {
        "rank_corr": spearman(forecast, real),
        "cheap_hit": len(cheap & _top(forecast, k, False)) / k if k else None,
        "dear_hit": len(dear & _top(forecast, k, True)) / k if k else None,
        "level_bias": sum(f - r for f, r in zip(forecast, real, strict=True)) / n if n else None,
        "spread_error": (max(forecast) - min(forecast)) - (max(real) - min(real)) if n else None,
    }


def mean_metrics(days: Sequence[Mapping[str, float | None]]) -> dict[str, Any]:
    """The mean of ``day_metrics`` over whole days."""
    out: dict[str, Any] = {"days": len(days)}
    for key in ("rank_corr", "cheap_hit", "dear_hit", "level_bias", "spread_error"):
        values = [float(v) for d in days if (v := d.get(key)) is not None]
        out[key] = round(sum(values) / len(values), 4) if values else None
    return out


# --- the band --------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BandRow:
    market: float
    low: float
    high: float
    real: float


def needed_scale(row: BandRow) -> float:
    """The factor on the band's half on the side of the real price that just holds it."""
    if row.real >= row.market:
        width, miss = row.high - row.market, row.real - row.market
    else:
        width, miss = row.market - row.low, row.market - row.real
    if miss <= 1e-12:
        return 0.0
    return miss / width if width > 1e-12 else float("inf")


def scaled_inside(rows: Sequence[BandRow], factor: float) -> float | None:
    if not rows:
        return None
    return sum(1 for r in rows if needed_scale(r) <= factor + 1e-12) / len(rows)


def band_scale(rows: Sequence[BandRow], target: float = BAND_TARGET) -> float:
    """The factor (1–4) on the band around the forecast so that ``target`` of the real prices fall inside."""
    if not rows:
        return 1.0
    needed = sorted(needed_scale(r) for r in rows)
    index = min(len(needed) - 1, max(0, int(target * len(needed) + 0.999999) - 1))
    factor = needed[index]
    return min(max(factor, 1.0), BAND_MAX)


# --- which source ------------------------------------------------------------------------------------


def choose_source(stats: Mapping[str, Mapping[str, Any]], days: int) -> dict[str, Any]:
    """§2.4: ``stats`` per source: ``suspect`` (bool), ``rank_corr`` and ``level_bias`` (mean of day
    1–3) and ``mean_error``. ``advice`` only after ``CHOICE_MIN_DAYS`` days with both; never switches."""
    names = sorted(stats)
    reasons: list[str] = []
    candidates = [n for n in names if not stats[n].get("suspect")]
    if len(candidates) < len(names):
        reasons.append("suspect_offset: " + ", ".join(n for n in names if n not in candidates))
    if not candidates:
        candidates = names
    best: str | None = candidates[0] if len(candidates) == 1 else None
    if best is None:
        ranked = [n for n in candidates if stats[n].get("rank_corr") is not None]
        if len(ranked) == len(candidates):
            ranked.sort(key=lambda n: -float(stats[n]["rank_corr"]))
            if float(stats[ranked[0]]["rank_corr"]) - float(stats[ranked[1]]["rank_corr"]) >= RANK_CLOSE:
                best = ranked[0]
                reasons.append("rank_corr")
    if best is None:
        biased = [n for n in candidates if stats[n].get("level_bias") is not None]
        if len(biased) == len(candidates):
            biased.sort(key=lambda n: abs(float(stats[n]["level_bias"])))
            if abs(float(stats[biased[0]]["level_bias"])) < abs(float(stats[biased[1]]["level_bias"])):
                best = biased[0]
                reasons.append("level_bias")
    if best is None:
        errors = [n for n in candidates if stats[n].get("mean_error") is not None]
        if errors:
            errors.sort(key=lambda n: float(stats[n]["mean_error"]))
            best = errors[0]
            reasons.append("mean_error")
    return {"better": best or "equal", "reasons": reasons, "days": days, "advice": days >= CHOICE_MIN_DAYS and best is not None}
