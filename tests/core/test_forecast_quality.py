"""Price forecast quality: kind of price, fixed offset, order, band and choice (OPDRACHT-prijsverwachting-dyntarnl-rangorde §3)."""

from __future__ import annotations

import random

import pytest

from zephyr_core.forecast_quality import (
    BandRow,
    band_scale,
    choose_source,
    day_metrics,
    price_kind,
    scaled_inside,
    suspect_offset,
    to_market,
)

ET, VAT = 0.09161, 0.21
TAX_VAT = ET * (1 + VAT)  # 0.1108


def _day(seed: int = 1, n: int = 96) -> list[float]:
    rng = random.Random(seed)
    return [round(0.05 + 0.25 * rng.random(), 5) for _ in range(n)]


def test_a_forecast_with_energy_tax_read_as_market_is_a_suspect_offset() -> None:
    real = _day()
    forecast = [r + TAX_VAT + random.Random(i).uniform(-0.002, 0.002) for i, r in enumerate(real)]
    found = suspect_offset(list(zip(forecast, real, strict=True)), ET, VAT)
    assert found is not None and found["part"] == "energy_tax_incl_vat"
    assert found["amount"] == pytest.approx(0.111, abs=0.002)
    # The same run read as with_tax_vat: back to the market price, no fixed offset.
    back = [to_market(f, "with_tax_vat", ET, VAT) for f in forecast]
    assert suspect_offset(list(zip(back, real, strict=True)), ET, VAT) is None


def test_errors_to_both_sides_are_no_offset() -> None:
    real = _day()
    forecast = [r + (0.11 if i % 2 else -0.11) for i, r in enumerate(real)]
    assert suspect_offset(list(zip(forecast, real, strict=True)), ET, VAT) is None


def test_the_kind_comes_from_published_quarters() -> None:
    market = _day(n=8)
    assert price_kind([(m, m) for m in market], ET, VAT)[0] == "market"  # type: ignore[index]
    assert price_kind([(m + ET, m) for m in market], ET, VAT)[0] == "with_tax"  # type: ignore[index]
    kind, how = price_kind([(m + TAX_VAT, m) for m in market], ET, VAT)  # type: ignore[misc]
    assert kind == "with_tax_vat" and how["how"] == "published" and how["quarters"] == 8
    assert price_kind([(m * 1.21, m) for m in market], ET, VAT)[0] == "market_vat"  # type: ignore[index]
    assert price_kind([(m, m) for m in market[:3]], ET, VAT) is None  # too few
    assert price_kind([(m + 0.05, m) for m in market], ET, VAT) is None  # nothing known


def test_a_fixed_offset_keeps_the_order() -> None:
    real = _day()
    m = day_metrics([r + 0.10 for r in real], real)
    assert m["rank_corr"] == pytest.approx(1.0)
    assert m["cheap_hit"] == 1.0 and m["dear_hit"] == 1.0
    assert m["level_bias"] == pytest.approx(0.10)
    assert m["spread_error"] == pytest.approx(0.0)


def test_the_right_level_in_the_reverse_order() -> None:
    real = sorted(_day())
    forecast = list(reversed(real))
    m = day_metrics(forecast, real)
    assert m["rank_corr"] == pytest.approx(-1.0, abs=1e-3)
    assert m["cheap_hit"] == 0.0 and m["dear_hit"] == 0.0
    assert m["level_bias"] == pytest.approx(0.0, abs=1e-12)


def test_the_band_is_scaled_to_80_percent_and_at_most_4() -> None:
    rows = []
    for i in range(100):
        # Half inside the band (±0.02), half at 1.5× its half-width outside.
        miss = 0.01 if i % 2 else 0.03
        rows.append(BandRow(0.20, 0.18, 0.22, 0.20 + (miss if i % 4 < 2 else -miss)))
    assert scaled_inside(rows, 1.0) == pytest.approx(0.5)
    f = band_scale(rows)
    assert f == pytest.approx(1.5)
    assert scaled_inside(rows, f) >= 0.8  # type: ignore[operator]
    far = [BandRow(0.20, 0.19, 0.21, 0.40) for _ in range(10)]
    assert band_scale(far) == 4.0
    assert band_scale([BandRow(0.2, 0.1, 0.3, 0.2)] * 10) == 1.0  # all inside: never narrower


def test_a_source_with_a_fixed_offset_does_not_win() -> None:
    choice = choose_source(
        {"a": {"suspect": True, "mean_error": 0.10, "rank_corr": 0.9}, "b": {"suspect": False, "mean_error": 0.11, "rank_corr": 0.8}}, 20
    )
    assert choice["better"] == "b" and choice["advice"] is True


def test_order_before_level_before_mean_error() -> None:
    by_rank = choose_source(
        {"a": {"rank_corr": 0.9, "level_bias": 0.2, "mean_error": 0.2}, "b": {"rank_corr": 0.7, "level_bias": 0.0, "mean_error": 0.1}}, 10
    )
    assert by_rank["better"] == "a" and by_rank["reasons"] == ["rank_corr"] and by_rank["advice"] is False  # < 14 days
    by_level = choose_source(
        {"a": {"rank_corr": 0.80, "level_bias": 0.1, "mean_error": 0.1}, "b": {"rank_corr": 0.82, "level_bias": -0.02, "mean_error": 0.2}},
        20,
    )
    assert by_level["better"] == "b" and by_level["reasons"] == ["level_bias"]
