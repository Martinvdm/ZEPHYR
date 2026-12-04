"""OPDRACHT-sensoren-pack-cycli §2."""

from __future__ import annotations

import pytest

from zephyr_core.cycles import set_cycles, total_cycles


def test_cycles_of_a_set_and_the_battery() -> None:
    one = set_cycles(6.5, 3.84, 15, 100)
    assert one is not None and one.usable_kwh == pytest.approx(3.264)
    assert round(one.value or 0, 2) == 1.99
    with_offset = set_cycles(6.5, 3.84, 15, 100, offset=10)
    assert with_offset is not None and round(with_offset.value or 0, 2) == 11.99
    two = set_cycles(3.264, 3.84, 15, 100)
    three = set_cycles(0.0, 3.84, 15, 100)
    assert two is not None and three is not None
    total = total_cycles([with_offset, two, three])
    assert total is not None and total.usable_kwh == pytest.approx(9.792)
    # (6.5 + 3.264) / 9.792 + 10 / 3 (the offset weighted over three equal sets)
    assert total.value == pytest.approx(9.764 / 9.792 + 10 / 3)


def test_no_cycles_without_a_counter_or_a_capacity() -> None:
    assert set_cycles(None, 3.84, 15, 100) is None
    assert set_cycles(1.0, 0.0, 15, 100) is None
    assert set_cycles(1.0, 3.84, 100, 100) is None
    assert total_cycles([]) is None
