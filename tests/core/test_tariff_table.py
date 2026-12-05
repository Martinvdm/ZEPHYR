"""The central tariff table as ZEPHYR uses it (P4): suppliers, own values, hour average."""

from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest

from zephyr_core.tariff_table import CUSTOM, TableError, billed_market, parse_table

ROOT = Path(__file__).resolve().parents[2]
SHIPPED: dict[str, Any] = json.loads((ROOT / "custom_components/zephyr/data/tariffs.json").read_text(encoding="utf-8"))
DAY = dt.date(2026, 12, 1)


def test_shipped_table_offers_all_nl_suppliers() -> None:
    table = parse_table(SHIPPED)
    ids = [key for key, _name in table.choices()]
    assert {"tibber", "zonneplan", "frank_energie", "anwb_energie"} <= set(ids)
    assert len(ids) == sum(1 for s in SHIPPED["suppliers"].values() if s.get("country", "NL") == "NL")


def test_own_values_win_and_are_excl_vat() -> None:
    table = parse_table(SHIPPED)
    tibber = table.tariffs("tibber", DAY)
    assert tibber is not None and tibber.markup_import == pytest.approx(0.018 / 1.21)
    own = table.tariffs("tibber", DAY, {"markup_import": 0.02})
    assert own is not None and own.markup_import == 0.02
    assert own.energy_tax == tibber.energy_tax and own.vat == pytest.approx(21.0)


def test_custom_needs_the_import_margin() -> None:
    table = parse_table(SHIPPED)
    assert table.tariffs(CUSTOM, DAY) is None
    custom = table.tariffs(CUSTOM, DAY, {"markup_import": 0.01, "markup_export": 0.0})
    assert custom is not None and custom.resolution_minutes == 15 and custom.missing == ()


def test_unpublished_export_margin_is_missing_not_blocking() -> None:
    table = parse_table(SHIPPED)
    frank = table.tariffs("frank_energie", DAY)
    assert frank is not None and frank.markup_export is None and "markup_export" in frank.missing
    assert frank.resolution_minutes == 60
    start = dt.datetime(2027, 1, 5, 12, tzinfo=dt.UTC)
    assert frank.sell(0.10, start)[0] == pytest.approx(0.10)  # outside net metering: the market price
    assert table.tariffs("frank_energie", DAY, {"markup_export": -0.02}).missing == ()  # type: ignore[union-attr]


def test_field_info_shows_source_and_date() -> None:
    info = parse_table(SHIPPED).field_info("tibber", DAY)
    assert info["markup_import"]["value"] == 0.018 and info["markup_import"]["incl_vat"] is True
    assert info["markup_import"]["source"].startswith("https://") and info["markup_import"]["checked"]


def test_wrong_format_is_refused() -> None:
    data = copy.deepcopy(SHIPPED)
    data["format"] = 1
    with pytest.raises(TableError):
        parse_table(data)


def test_hourly_supplier_bills_the_hour_average() -> None:
    hour = dt.datetime(2026, 12, 1, 10, tzinfo=dt.UTC)
    prices = {hour + dt.timedelta(minutes=15 * i): p for i, p in enumerate((0.10, 0.20, 0.30, 0.40))}
    q2 = hour + dt.timedelta(minutes=15)
    assert billed_market(q2, 0.20, 15, prices.get) == 0.20
    assert billed_market(q2, 0.20, 60, prices.get) == pytest.approx(0.25)
    # Only the known quarters count.
    assert billed_market(q2, 0.20, 60, lambda t: None) == 0.20


def test_days_before_the_first_period_use_the_earliest_values() -> None:
    table = parse_table(SHIPPED)
    early = table.tariffs("tibber", dt.date(2026, 6, 1))
    assert early is not None and early.markup_import == pytest.approx(0.018 / 1.21)


def test_net_metering_ends_with_the_local_day() -> None:
    """As the core decides it (per local day): the first quarter of 1-1-2027 local time (23:00 UTC
    on 31-12) already has no net metering; the last one of 2026 still has."""
    import datetime as dt

    from zephyr_core.vendor.energieprijzen_core.pricing import country_rates

    table = parse_table(SHIPPED)
    assert country_rates(SHIPPED, dt.date(2026, 12, 31))[2] is True
    assert country_rates(SHIPPED, dt.date(2027, 1, 1))[2] is False
    tibber = table.tariffs("tibber", dt.date(2026, 12, 31))
    assert tibber is not None
    first = dt.datetime(2026, 12, 31, 23, 0, tzinfo=dt.UTC)  # 00:00 local on 1-1-2027
    last = dt.datetime(2026, 12, 31, 22, 45, tzinfo=dt.UTC)  # 23:45 local on 31-12-2026
    assert tibber.sell(0.10, first)[1] == 0.0
    assert tibber.sell(0.10, last)[1] != 0.0
    be = table.tariffs("eneco_be", dt.date(2026, 12, 15), grid_area="fluvius_west")
    assert be is not None and be.sell(0.10, last)[1] == 0.0  # Belgium: never
