"""OPDRACHT-recorder-belasting §5: what reaches the recorder."""

from __future__ import annotations

from zephyr_core.record_throttle import PowerThrottle, RssiThrottle, SlowThrottle


def test_noise_around_800_w_at_most_once_per_10_s() -> None:
    t = PowerThrottle()
    writes = sum(t.should_write(800 + (5 if i % 2 else -5), float(i)) for i in range(600))
    assert writes <= 600 / 10 + 1


def test_step_to_zero_and_sign_change_at_once() -> None:
    t = PowerThrottle()
    assert t.should_write(800, 0.0)
    assert t.should_write(0, 2.0)
    t2 = PowerThrottle()
    assert t2.should_write(-50, 0.0)
    assert t2.should_write(50, 1.5)


def test_never_twice_within_a_second() -> None:
    t = PowerThrottle()
    assert t.should_write(800, 0.0)
    assert not t.should_write(0, 0.5)
    assert t.should_write(0, 1.0)


def test_counter_at_most_12_per_hour() -> None:
    t = SlowThrottle()
    writes = sum(t.should_write(i, i * 3600 / 170) for i in range(170))
    assert writes <= 12


def test_counter_first_change_after_a_pause() -> None:
    t = SlowThrottle()
    assert t.should_write(5, 0.0)
    assert t.should_write(6, 400.0)
    assert not t.should_write(7, 401.0)


def test_rssi_between_61_and_63_at_most_once_per_5_min() -> None:
    t = RssiThrottle()
    writes = sum(t.value(-61.0 - (i % 3), float(i * 5))[0] for i in range(120))  # 10 min
    assert writes <= 3


def test_written_elsewhere_counts_from_then() -> None:
    t = PowerThrottle()
    assert t.should_write(800, 0.0)
    t.written(None, 5.0)  # offline written at once
    assert t.should_write(790, 6.5)  # back: a value after None
    assert not t.should_write(795, 7.0)
