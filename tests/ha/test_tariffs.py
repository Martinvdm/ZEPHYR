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
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.tariff_provider import ISSUE_MISSING, META_URL, SHIPPED, TABLE_URL, TariffProvider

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
    assert issue is not None and issue.translation_placeholders == {"supplier": "Frank Energie", "fields": "markup_export"}
    entry.runtime_data.tariffs.apply_options({"tariff_supplier": "frank_energie", "tariff_markup_export": -0.02})  # type: ignore[union-attr]
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_MISSING) is None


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
