"""P4 §8: the published test vectors of energieprijzen-nl-be, for the vendored core and for
ZEPHYR's own path (table → Tariffs per day, hour average for hourly suppliers)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from zephyr_core.tariff_table import billed_market, parse_table
from zephyr_core.vendor.energieprijzen_core import __version__ as core_version
from zephyr_core.vendor.energieprijzen_core.vectors import check_vectors

ROOT = Path(__file__).resolve().parents[2]
TABLE = json.loads((ROOT / "custom_components/zephyr/data/tariffs.json").read_text(encoding="utf-8"))
VECTORS = json.loads((ROOT / "tests/fixtures/tariff_testvectors.json").read_text(encoding="utf-8"))


def test_vendored_core_passes_the_vectors() -> None:
    assert VECTORS["core_version"] == core_version
    assert check_vectors(VECTORS, TABLE) == []


@pytest.mark.parametrize("vector", VECTORS["vectors"], ids=lambda v: f"{v['supplier']}-{v['date']}-{len(v['user_values'])}")
def test_zephyr_tariffs_match_the_vectors(vector: dict) -> None:
    table = parse_table(TABLE)
    day = dt.date.fromisoformat(vector["date"])
    tariffs = table.tariffs(vector["supplier"], day, vector["user_values"])
    assert tariffs is not None
    market = {dt.datetime.fromisoformat(m["start"]): m["price"] for m in vector["market"]}
    tol = VECTORS["tolerance"] * 10
    for expected in vector["expected"]:
        start = dt.datetime.fromisoformat(expected["start"])
        billed = billed_market(start, market[start], tariffs.resolution_minutes, market.get)
        assert billed == pytest.approx(expected["market"], abs=tol)
        assert tariffs.buy(billed) == pytest.approx(expected["buy"], abs=tol), start
        sell, part = tariffs.sell(billed, start, expected["daylight"])
        within, outside = expected["sell_in_saldo"], expected["sell"]
        if within is not None:
            assert sell == pytest.approx(within, abs=tol), start
            if outside is not None:
                assert part == pytest.approx(within - outside, abs=tol)
        elif outside is not None:
            assert sell == pytest.approx(outside, abs=tol), start
            assert part == 0.0
        else:
            # No export margin known: ZEPHYR counts the market price (P4 §7) and asks for the value.
            assert sell == pytest.approx(billed, abs=tol)
            assert "markup_export" in tariffs.missing


@pytest.mark.parametrize("vector", VECTORS["fixed_vectors"], ids=lambda v: f"fixed-{v['date']}")
def test_zephyr_fixed_contract_matches_the_vectors(vector: dict) -> None:
    """V18 through ZEPHYR's path: amounts entered incl. VAT (as on a tariff sheet), the core's results."""
    table = parse_table(TABLE)
    day = dt.date.fromisoformat(vector["date"])
    c = vector["contract"]
    vat = 1.21
    entered = {
        "supply": c["supply"] * vat,
        "supply_offpeak": None if c.get("supply_offpeak") is None else c["supply_offpeak"] * vat,
        "feed_in": c.get("feed_in"),
        "feed_in_cost": (c.get("feed_in_cost") or 0.0) * vat,
    }
    tariffs = table.fixed_tariffs(day, entered)
    assert tariffs is not None
    tol = VECTORS["tolerance"] * 10
    for expected in vector["expected"]:
        start = dt.datetime.fromisoformat(expected["start"])
        assert tariffs.offpeak(start) == expected["offpeak"]
        assert tariffs.buy(0.123, start) == pytest.approx(expected["buy"], abs=tol), start
        sell, part = tariffs.sell(0.123, start)
        if expected["sell_in_saldo"] is not None:
            assert sell == pytest.approx(expected["sell_in_saldo"], abs=tol)
            assert sell - part == pytest.approx(expected["sell"], abs=tol)
        else:
            assert sell == pytest.approx(expected["sell"], abs=tol) and part == 0.0


@pytest.mark.parametrize("vector", VECTORS["be_vectors"], ids=lambda v: f"be-{v['supplier']}-{v['grid_area']}-{v['date']}")
def test_zephyr_belgian_tariffs_match_the_vectors(vector: dict) -> None:
    """Core 0.12 (P5b-1) through ZEPHYR's path: grid area, no net metering, factor on Belpex."""
    table = parse_table(TABLE)
    day = dt.date.fromisoformat(vector["date"])
    tariffs = table.tariffs(vector["supplier"], day, vector["user_values"], grid_area=vector["grid_area"])
    assert tariffs is not None and tariffs.country == "BE"
    market = {dt.datetime.fromisoformat(m["start"]): m["price"] for m in vector["market"]}
    tol = VECTORS["tolerance"] * 10
    for expected in vector["expected"]:
        start = dt.datetime.fromisoformat(expected["start"])
        billed = billed_market(start, market[start], tariffs.resolution_minutes, market.get)
        assert billed == pytest.approx(expected["market"], abs=tol)
        assert tariffs.buy(billed) == pytest.approx(expected["buy"], abs=tol), start
        sell, part = tariffs.sell(billed, start)
        assert part == 0.0  # no net metering
        if expected["sell"] is not None:
            assert sell == pytest.approx(expected["sell"], abs=tol), start
