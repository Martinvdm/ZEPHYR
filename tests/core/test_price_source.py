"""Is a price sensor the bare market price? (IDEE-prijsbron-automatisch)"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from zephyr_core.price_source import BARE, CENTS, MARKUP, UNKNOWN, VAT, classify, hourly, resolution_minutes

T0 = datetime(2026, 11, 30, 23, 0, tzinfo=UTC)
REF = {T0 + timedelta(hours=h): 0.06 + 0.01 * (h % 12) for h in range(24)}


def _sensor(f: float = 1.0, add: float = 0.0) -> dict[datetime, float]:
    return {h: p * f + add for h, p in REF.items()}


def test_bare_vat_cents_markup() -> None:
    assert classify(_sensor(add=0.001), REF).status == BARE
    assert classify(_sensor(1.21), REF).status == VAT
    assert classify(_sensor(100.0), REF).status == CENTS
    assert classify(_sensor(add=0.11), REF).status == MARKUP  # energy tax and markup, no VAT
    assert classify(_sensor(1.21, add=0.13), REF).status == MARKUP  # all-in


def test_too_few_hours() -> None:
    few = dict(list(REF.items())[:3])
    assert classify(few, REF).status == UNKNOWN


def test_quarters_to_hours_and_resolution() -> None:
    quarters = [(T0 + timedelta(minutes=15 * q), 0.1 + 0.01 * (q % 4)) for q in range(8)]
    assert resolution_minutes(s for s, _ in quarters) == 15
    assert hourly(quarters)[T0] == 0.1 + 0.015
    assert resolution_minutes(T0 + timedelta(hours=h) for h in range(5)) == 60
