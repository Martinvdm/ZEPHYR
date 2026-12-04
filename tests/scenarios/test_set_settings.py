"""OPDRACHT-verdeler-opties §1: per set Set gebruiken, own maximum and own minimum SOC."""

from __future__ import annotations

from dataclasses import replace

from conftest import load_fixture
from zephyr_core.engine import Mode, SetView, ZephyrEngine
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report


def _view(key: str, number: int, soc: int) -> SetView:
    data = load_fixture("deliver_760")
    data["properties"].update(electricLevel=soc, outputHomePower=0, packInputPower=0, outputLimit=0, inputLimit=0)
    return SetView(key, number, parse_report(data), True, capacity_kwh=1.92)


def _run(views: list[SetView], house: float = 1200.0, seconds: int = 60) -> dict[str, int]:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=100), Mode.ZERO_METER)
    e.set_live(True, 0.0, views)
    targets: dict[str, int] = {}
    for t in range(seconds):
        e.p1_reported(float(t), house + (t % 2))
        targets = e.step(float(t), views, report_age=0.5).targets
    return targets


def test_a_set_not_in_use_gets_nothing() -> None:
    a, b = _view("a", 1, 80), _view("b", 2, 60)
    assert _run([replace(a, enabled=False), b])["a"] == 0
    assert _run([replace(a, enabled=False), b])["b"] < 0


def test_own_maximum_per_set() -> None:
    a = replace(_view("a", 1, 80), own_max_deliver=300)
    targets = _run([a, _view("b", 2, 60)], house=600.0, seconds=120)
    assert -300 <= targets["a"] <= 0


def test_own_minimum_soc_counts_as_empty() -> None:
    """B24: set a at 25 % with its own minimum 30 %: it does not deliver, set b takes over."""
    a = replace(_view("a", 1, 25), own_min_soc=30.0)
    targets = _run([a, _view("b", 2, 60)])
    assert targets["a"] == 0 and targets["b"] < 0
