"""The battery working against the meter, per second (OPDRACHT-accu-naar-net §3.1)."""

from __future__ import annotations

import pytest

from zephyr_core.costs import QuarterMeter, add_to_day


def _run(
    load: callable, battery_deliver: float = 0.0, battery_charge: float = 0.0, deliberate: bool = False, p1_every: int = 10
) -> QuarterMeter:  # type: ignore[valid-type]
    """900 s: the house load per second, the battery constant; the P1 (and so the grid) every ``p1_every`` s."""
    meter = QuarterMeter()
    grid = 0.0
    expected_export = expected_import = 0.0
    for t in range(900):
        if t % p1_every == 0:
            grid = load(t) - battery_deliver + battery_charge
        meter.sample(float(t), grid, battery_charge, battery_deliver, 0.0, True, deliberate)
        expected_export += min(max(-grid, 0.0), battery_deliver) / 3_600_000
        if not deliberate:
            expected_import += min(max(grid, 0.0), battery_charge) / 3_600_000
    done = meter.take(900.0)
    _run.expected = (expected_export, expected_import)  # type: ignore[attr-defined]
    return done


def test_pulsing_load_with_a_delivering_battery() -> None:
    done = _run(lambda t: 300.0 if (t // 20) % 2 else 1800.0, battery_deliver=1000.0)
    export, _ = _run.expected  # type: ignore[attr-defined]
    assert done.export_while_discharging_kwh > 0.05
    assert done.export_while_discharging_kwh == pytest.approx(export, abs=1e-4)


def test_constant_load_and_battery_are_zero() -> None:
    done = _run(lambda t: 800.0, battery_deliver=800.0)
    assert done.export_while_discharging_kwh == 0.0
    assert done.import_while_charging_kwh == 0.0


def test_charging_while_importing_counts_unless_planned() -> None:
    done = _run(lambda t: 300.0 if (t // 20) % 2 else 0.0, battery_charge=200.0)
    assert done.import_while_charging_kwh > 0
    planned = _run(lambda t: 300.0, battery_charge=2000.0, deliberate=True)
    assert planned.import_while_charging_kwh == 0.0


def test_day_total() -> None:
    day: dict[str, float] = {}
    add_to_day(day, {"start": "x", "export_while_discharging_kwh": 0.07, "import_while_charging_kwh": 0.01})
    add_to_day(day, {"start": "y", "export_while_discharging_kwh": 0.02})
    assert day["export_while_discharging_kwh"] == pytest.approx(0.09)
    assert day["import_while_charging_kwh"] == pytest.approx(0.01)
