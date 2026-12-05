"""Central tariff table in Home Assistant (P4): supplier choice, own values, meta.json and sha256."""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import date
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.tariff_provider import (
    ISSUE_BE_VALUES,
    ISSUE_CERTIFICATES,
    ISSUE_COUNTRY,
    ISSUE_FIXED_FEE,
    ISSUE_GRID_AREA,
    ISSUE_MISSING,
    META_URL,
    SHIPPED,
    TABLE_URL,
    TariffProvider,
)

from .conftest import FakeSets
from .test_costs import _run, _setup

REAL_FETCH = TariffProvider.async_fetch


def _shipped() -> dict[str, Any]:
    return copy.deepcopy(json.loads(SHIPPED.read_text(encoding="utf-8")))


def _publish(aioclient_mock: AiohttpClientMocker, data: dict[str, Any], sha: str | None = None) -> str:
    body = json.dumps(data, separators=(",", ":")).encode()
    digest = hashlib.sha256(body).hexdigest()
    aioclient_mock.get(META_URL, text=json.dumps({"format": 2, "sha256": sha or digest, "core_version": "0.7.0"}))
    aioclient_mock.get(TABLE_URL, content=body)
    return digest


async def _supplier_options(hass: HomeAssistant, entry: Any) -> list[str]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    key = next(k for k in result["data_schema"].schema if k == "tariff_supplier")
    values = [o["value"] for o in result["data_schema"].schema[key].config["options"]]
    hass.config_entries.options.async_abort(result["flow_id"])
    return values


async def test_all_suppliers_are_offered(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    offered = await _supplier_options(hass, entry)
    assert offered[0] == "own" and {"tibber", "zonneplan", "frank_energie"} <= set(offered)


async def test_supplier_from_table_and_own_override(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    # The setup fills in an own import margin (0.0165): it wins over Tibber's value in the table.
    entry = await _setup(hass, fake_sets, freezer, tariff_supplier="tibber")
    await _run(hass, freezer, 10)
    await _run(hass, freezer, 900)
    record = entry.runtime_data.costs.current[-1]
    provider = entry.runtime_data.tariffs
    assert provider is not None
    own = provider.tariffs_for(freezer().date())
    assert own.markup_import == 0.0165
    assert record["buy"] == pytest.approx((0.10 + 0.0165 + own.energy_tax) * 1.21, abs=1e-5)
    assert "Tibber" in hass.states.get("sensor.zephyr_costs_today").attributes["tariffs"]
    # Emptied: the table's value (stated incl. VAT there).
    provider.apply_options({"tariff_supplier": "tibber"})
    day = date(2026, 12, 1)  # Tibber is in the table from 30-11-2026
    assert provider.tariffs_for(day).markup_import == pytest.approx(0.018 / 1.21)
    assert provider.field_info(day)["markup_import"]["value"] == 0.018


async def test_missing_export_margin_raises_a_repair(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, fake_sets, freezer, tariff_supplier="frank_energie")
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING)
    assert issue is not None and issue.translation_placeholders == {"supplier": "Frank Energie (per uur)", "fields": "markup_export"}
    entry.runtime_data.tariffs.apply_options({"tariff_supplier": "frank_energie", "tariff_markup_export": -0.02})  # type: ignore[union-attr]
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING) is None


async def test_a_belgian_supplier_needs_the_grid_area(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Core 0.12: Belgian prices with the grid area; without it a notice and no prices."""
    entry = await _setup(hass, fake_sets, freezer, tariff_supplier="eneco_be", tariff_country="BE")
    tariffs = entry.runtime_data.tariffs
    assert tariffs is not None
    assert tariffs.tariffs_for(dt_util.now().date()).missing == ("grid_area",)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_GRID_AREA)
    assert issue is not None and issue.translation_placeholders == {"supplier": "Eneco (Zon & Wind Dynamisch)"}
    tariffs.apply_options(
        {"tariff_supplier": "eneco_be", "tariff_country": "BE", "tariff_region": "VL", "tariff_grid_area": "fluvius_west"}
    )
    got = tariffs.tariffs_for(dt_util.now().date())
    assert got.country == "BE" and got.vat == 6.0 and got.grid_area == "fluvius_west"
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_GRID_AREA) is None
    # A fixed contract in Belgium: no rules yet.
    tariffs.apply_options({"tariff_supplier": "fixed", "tariff_country": "BE", "tariff_fixed_supply": 0.3})
    assert tariffs.tariffs_for(dt_util.now().date()).missing == ("country",)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_COUNTRY) is not None
    # Own tariffs in Belgium: Belgian rules.
    tariffs.apply_options({"tariff_supplier": "own", "tariff_country": "BE", "tariff_grid_area": "fluvius_west"})
    assert tariffs.tariffs_for(dt_util.now().date()).country == "BE"
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_COUNTRY) is None


async def test_belgian_notices_for_what_the_table_lacks(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """Core 0.13: certificates counted as 0, no fixed fee, a supplier without amounts."""
    be = {"tariff_country": "BE", "tariff_region": "VL", "tariff_grid_area": "fluvius_west"}
    entry = await _setup(hass, fake_sets, freezer, tariff_supplier="totalenergies", tariff_fixed_month=0.0, **be)
    tariffs = entry.runtime_data.tariffs
    assert tariffs is not None
    reg = ir.async_get(hass)
    got = tariffs.tariffs_for(dt_util.now().date())
    assert got.country == "BE" and "certificates_kwh" in got.missing
    assert reg.async_get_issue(DOMAIN, ISSUE_CERTIFICATES) is not None
    assert reg.async_get_issue(DOMAIN, ISSUE_MISSING) is not None  # markup_export
    tariffs.apply_options({"tariff_supplier": "totalenergies", "tariff_certificates_kwh": 0.015, "tariff_markup_export": -0.01, **be})
    assert tariffs.tariffs_for(dt_util.now().date()).certificates_kwh == 0.015
    assert reg.async_get_issue(DOMAIN, ISSUE_CERTIFICATES) is None and reg.async_get_issue(DOMAIN, ISSUE_MISSING) is None
    # A supplier without amounts in the table yet: no prices, a notice.
    tariffs.apply_options({"tariff_supplier": "luminus", **be})
    assert tariffs.tariffs_for(dt_util.now().date()).missing == ("supplier_values",)
    assert reg.async_get_issue(DOMAIN, ISSUE_BE_VALUES) is not None
    assert reg.async_get_issue(DOMAIN, ISSUE_FIXED_FEE) is None
    tariffs.apply_options({"tariff_supplier": "eneco_be", **be})
    assert reg.async_get_issue(DOMAIN, ISSUE_BE_VALUES) is None


async def test_fetch_only_when_meta_changed(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    provider = TariffProvider(hass, "test", {"tariff_supplier": "tibber"})
    await provider.async_start()
    assert provider.origin == "bundled"
    newer = _shipped()
    newer["updated"] = "2099-01-01"
    digest = _publish(aioclient_mock, newer)
    assert await REAL_FETCH(provider)
    assert provider.origin == "downloaded" and provider.table is not None and provider.table.updated.year == 2099
    assert provider.last_good_sha == digest and provider.diagnostics()["last_error"] is None
    calls = aioclient_mock.call_count
    assert await REAL_FETCH(provider)  # same sha256: only meta.json
    assert aioclient_mock.call_count == calls + 1
    # A restart keeps the last good table.
    again = TariffProvider(hass, "test", {"tariff_supplier": "tibber"})
    await again.async_start()
    assert again.origin == "last_good" and again.table is not None and again.table.updated.year == 2099


async def test_bad_download_keeps_the_table(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    provider = TariffProvider(hass, "test", {})
    await provider.async_start()
    _publish(aioclient_mock, _shipped(), sha="0" * 64)
    assert not await REAL_FETCH(provider)
    assert provider.origin == "bundled" and "sha256" in str(provider.last_error)
    aioclient_mock.clear_requests()
    broken = _shipped()
    broken["format"] = 3
    _publish(aioclient_mock, broken)
    assert not await REAL_FETCH(provider)
    assert provider.origin == "bundled" and provider.rejected


async def test_old_stored_table_does_not_block_the_start(hass: HomeAssistant, hass_storage: dict[str, Any]) -> None:
    """0.8.148: the store of the old table (version 1, format 1) must not stop ZEPHYR from loading."""
    hass_storage["zephyr.test.tariff_table"] = {
        "version": 1,
        "minor_version": 1,
        "key": "zephyr.test.tariff_table",
        "data": {"fetched_at": "2026-11-25T00:00:00+00:00", "supplier": "zonneplan", "data": {"format": 1}},
    }
    provider = TariffProvider(hass, "test", {"tariff_supplier": "tibber"})
    await provider.async_start()
    assert provider.origin == "bundled" and provider.table is not None
    await hass.async_block_till_done()
    assert "zephyr.test.tariff_table" not in hass_storage


async def test_a_table_that_needs_a_newer_core_raises_a_repair(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """Core 0.10: a table with a higher ``min_core`` is not used; a repair asks to update until a table fits again."""
    from custom_components.zephyr.tariff_provider import ISSUE_CORE

    provider = TariffProvider(hass, "test", {"tariff_supplier": "tibber"})
    await provider.async_start()
    newer = _shipped()
    newer["min_core"] = "99.0.0"
    _publish(aioclient_mock, newer)
    assert not await REAL_FETCH(provider)
    assert provider.origin == "bundled" and provider.needs_core == "99.0.0"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_CORE)
    assert issue is not None and issue.translation_placeholders == {"needs_core": "99.0.0"}
    aioclient_mock.clear_requests()
    fits = _shipped()
    fits["updated"] = "2099-01-01"
    _publish(aioclient_mock, fits)
    assert await REAL_FETCH(provider)
    assert provider.needs_core is None and ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_CORE) is None


async def test_supplier_without_import_margin_asks_for_it(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    provider = entry.runtime_data.tariffs
    provider.apply_options({"tariff_supplier": "greenchoice"})
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING)
    assert issue is not None and "markup_import" in issue.translation_placeholders["fields"]
    provider.apply_options({"tariff_supplier": "greenchoice", "tariff_markup_import": 0.02, "tariff_markup_export": 0.0})
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING) is None


async def test_fixed_contract(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    """V18: own amounts as on the tariff sheet (incl. VAT); energy tax, VAT and net metering from the table."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    entry = await _setup(hass, fake_sets, freezer)
    assert "fixed" in await _supplier_options(hass, entry)
    provider = entry.runtime_data.tariffs
    options = {
        "tariff_supplier": "fixed",
        "tariff_fixed_supply": 0.121,
        "tariff_fixed_supply_offpeak": 0.0968,
        "tariff_fixed_feed_in": 0.05,
        "tariff_fixed_feed_in_cost": 0.0242,
    }
    provider.apply_options(options)
    tz = ZoneInfo("Europe/Amsterdam")
    noon = datetime(2026, 12, 1, 12, 0, tzinfo=tz)
    rates = provider.tariffs_for(noon.date())
    assert rates.buy(0.30, noon) == pytest.approx((0.10 + 0.09161) * 1.21)  # the market does not matter
    assert rates.buy(0.30, datetime(2026, 12, 1, 23, 30, tzinfo=tz)) == pytest.approx((0.08 + 0.09161) * 1.21)
    sell, part = rates.sell(0.30, noon)
    assert sell == pytest.approx((0.10 + 0.09161) * 1.21 - 0.02 * 1.21)  # within net metering (2026)
    assert sell - part == pytest.approx(0.05 - 0.02 * 1.21)
    later = provider.tariffs_for(date(2027, 1, 5))
    sell_2027, part_2027 = later.sell(0.30, datetime(2027, 1, 5, 12, 0, tzinfo=tz))
    assert sell_2027 == pytest.approx(0.05 - 0.02 * 1.21) and part_2027 == 0.0
    # Off-peak from 21:00
    provider.apply_options({**options, "tariff_offpeak_from": "21"})
    assert provider.tariffs_for(noon.date()).buy(0.0, datetime(2026, 12, 1, 21, 30, tzinfo=tz)) == pytest.approx((0.08 + 0.09161) * 1.21)
    # Without a feed-in: a repair asks for it.
    provider.apply_options({k: v for k, v in options.items() if k != "tariff_fixed_feed_in"})
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING)
    assert issue is not None and issue.translation_placeholders["fields"] == "feed_in"


async def test_supplier_from_the_table_ignores_own_amounts_it_knows(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory
) -> None:
    """OPDRACHT-eigen-tarieven-apart: an own margin kept from before does not silently stay in force."""
    entry = await _setup(hass, fake_sets, freezer)
    provider = entry.runtime_data.tariffs
    assert provider is not None
    day = date(2026, 12, 1)
    options = {"tariff_supplier": "tibber", "tariff_markup_import": 0.05}
    provider.apply_options(options)
    assert provider.tariffs_for(day).markup_import == pytest.approx(0.018 / 1.21)  # the table, not 0.05
    assert provider.ignored_own == ["markup_import"]
    # Own tariffs: the own amount counts again; nothing was wiped.
    provider.apply_options({**options, "tariff_supplier": "own"})
    assert provider.tariffs_for(day).markup_import == pytest.approx(0.05)
    assert provider.user == {"markup_import": 0.05}
    provider.apply_options(options)
    assert provider.tariffs_for(day).markup_import == pytest.approx(0.018 / 1.21)


async def test_own_amount_counts_where_the_table_has_none(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, fake_sets, freezer)
    provider = entry.runtime_data.tariffs
    assert provider is not None
    day = date(2026, 12, 1)
    provider.apply_options({"tariff_supplier": "frank_energie", "tariff_markup_export": -0.02})
    assert provider.field_info(day)["markup_export"] is None or provider.field_info(day)["markup_export"]["value"] is None
    assert provider.tariffs_for(day).markup_export == pytest.approx(-0.02)
    assert "markup_export" not in provider.ignored_own


async def test_settings_say_own_amounts_are_kept(hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory) -> None:
    from custom_components.zephyr.websocket_api import settings_view

    entry = await _setup(hass, fake_sets, freezer, tariff_supplier="tibber")
    view = settings_view(hass, entry)
    assert view["tariffs_own_kept"] is True and "own_not_counted" in view


async def test_own_amount_notice_is_logged_once(
    hass: HomeAssistant, fake_sets: FakeSets, freezer: FrozenDateTimeFactory, caplog: pytest.LogCaptureFixture
) -> None:
    """The notice that an own amount no longer counts comes once per supplier and field, also after a reload."""
    entry = await _setup(hass, fake_sets, freezer)
    provider = entry.runtime_data.tariffs
    options = {"tariff_supplier": "tibber", "tariff_markup_import": 0.05}
    provider.apply_options(options)
    day = date(2026, 12, 1)
    for _ in range(3):
        provider.tariffs_for(day)
    await hass.async_block_till_done()
    assert caplog.text.count("no longer count") == 1
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    provider = entry.runtime_data.tariffs
    provider.apply_options(options)
    provider.tariffs_for(day)
    assert caplog.text.count("no longer count") == 1
    assert provider.ignored_own == ["markup_import"]  # the diagnostics still show it
