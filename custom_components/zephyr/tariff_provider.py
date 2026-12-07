"""Which tariffs the cost log, the planner and curtailing use (B28, P4).

* The central tariff table of ``energieprijzen-nl-be`` (format 2) with its vendored core
  (``core/vendor/energieprijzen_core``) for the all-in rules.
* Once a day ZEPHYR reads ``meta.json``. Only when its sha256 differs from the last good table
  does it fetch ``tariffs.json``, checks the sha256 and the structure, and keeps it as the last
  good table. Order: fetched → last good → the copy shipped with this version (``data/tariffs.json``).
* Supplier ``own``: only the user's margins (the core's ``custom``), tax and VAT from the table.
  With a supplier every margin field the user fills in wins over the table (P4 §6), excl. VAT.
* A margin the supplier does not publish (``markup_export``) raises a repair (P4 §7); so does a
  supplier without a published import margin (``markup_import``) until the user fills it in.
* Supplier ``fixed``: a fixed or variable contract (V18) with the user's amounts per kWh.
* A table that needs a newer core (``min_core``) raises a repair; ZEPHYR keeps the last good table.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import aiohttp
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_TARIFF_CERTIFICATES,
    CONF_TARIFF_FIXED_FEED_IN,
    CONF_TARIFF_FIXED_FEED_IN_COST,
    CONF_TARIFF_FIXED_MONTH,
    CONF_TARIFF_FIXED_SUPPLY,
    CONF_TARIFF_FIXED_SUPPLY_OFFPEAK,
    CONF_TARIFF_GRID_AREA,
    CONF_TARIFF_MARKUP_EXPORT,
    CONF_TARIFF_MARKUP_EXPORT_IN_SALDO,
    CONF_TARIFF_MARKUP_IMPORT,
    CONF_TARIFF_OFFPEAK_FROM,
    CONF_TARIFF_SUPPLIER,
    DOMAIN,
    LOGGER,
    TARIFF_FIXED,
    TARIFF_OWN,
)
from .core.costs import Tariffs
from .core.tariff_table import CUSTOM, TariffTable, parse_table
from .core.vendor.energieprijzen_core import __version__ as CORE_VERSION
from .core.vendor.energieprijzen_core.tariff_table import choose_table

BASE_URL: Final = "https://cardinal808.github.io/energieprijzen-nl-be/v2/"
META_URL: Final = BASE_URL + "meta.json"
TABLE_URL: Final = BASE_URL + "tariffs.json"
FORMAT: Final = 2
SHIPPED = Path(__file__).parent / "data" / "tariffs.json"
CHECK_EVERY = timedelta(days=1)
FIRST_FETCH_DELAY = 60.0
"""s after startup before the first check (startup stays fast)."""
STORAGE_VERSION = 1
ISSUE_MISSING: Final = "tariff_value_missing"
ISSUE_COUNTRY: Final = "tariff_country_unsupported"
"""A contract ZEPHYR has no Belgian rules for yet (a fixed contract in Belgium)."""
ISSUE_GRID_AREA: Final = "tariff_grid_area_missing"
ISSUE_BE_VALUES: Final = "tariff_supplier_values_missing"
"""A Belgian supplier without amounts in the table yet (P5b-2): no prices until then."""
ISSUE_CERTIFICATES: Final = "tariff_certificates_missing"
"""Core 0.13: the supplier's certificates contribution is unknown: the import price is a bit low."""
ISSUE_FIXED_FEE: Final = "tariff_fixed_fee_missing"
"""Core 0.13: the supplier's fixed fee is unknown: the fixed costs per month only have data management."""
"""Core 0.12: Belgian prices need the grid area."""
ISSUE_CORE: Final = "tariff_table_needs_core"
FIXED_KEYS: Final = {
    "supply": CONF_TARIFF_FIXED_SUPPLY,
    "supply_offpeak": CONF_TARIFF_FIXED_SUPPLY_OFFPEAK,
    "feed_in": CONF_TARIFF_FIXED_FEED_IN,
    "feed_in_cost": CONF_TARIFF_FIXED_FEED_IN_COST,
}


def fixed_values(options: Mapping[str, Any]) -> dict[str, float | None]:
    """The amounts of a fixed contract as entered (incl. VAT, the feed-in as received); absent = None."""
    out: dict[str, float | None] = {}
    for name, key in FIXED_KEYS.items():
        value = options.get(key)
        out[name] = None if value is None or value == "" else float(value)
    return out


USER_KEYS: Final = {
    "markup_import": CONF_TARIFF_MARKUP_IMPORT,
    "markup_export": CONF_TARIFF_MARKUP_EXPORT,
    "markup_export_in_saldo": CONF_TARIFF_MARKUP_EXPORT_IN_SALDO,
    "certificates_kwh": CONF_TARIFF_CERTIFICATES,
}


def user_values(options: Mapping[str, Any]) -> dict[str, float]:
    """The margins the user filled in (€/kWh excl. VAT); absent = the table's value."""
    out: dict[str, float] = {}
    for name, key in USER_KEYS.items():
        value = options.get(key)
        if value is not None and value != "":
            out[name] = float(value)
    return out


def load_shipped() -> dict[str, Any] | None:
    """The table shipped with this version (blocking: call in the executor)."""
    try:
        data: dict[str, Any] = json.loads(SHIPPED.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        LOGGER.error("Shipped tariff table cannot be read: %s", err)
        return None
    return data


class TariffProvider:
    def __init__(self, hass: HomeAssistant, entry_id: str, options: Mapping[str, Any]) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.supplier: str = self._supplier(options)
        self.user = user_values(options)
        self.fixed = fixed_values(options)
        self.offpeak_from = int(options.get(CONF_TARIFF_OFFPEAK_FROM) or 23)
        self.fixed_month = float(options.get(CONF_TARIFF_FIXED_MONTH) or 0.0)
        self.options: Mapping[str, Any] = dict(options)
        self.grid_area: str | None = options.get(CONF_TARIFF_GRID_AREA) or None
        self.ignored_own: list[str] = []
        self._warned: set[str] = set()
        """``supplier:field`` already told once that the own amount does not count (kept in the store)."""
        self._stored: dict[str, Any] = {}
        """Own margins kept in the options that do not count with the chosen supplier (the table has them)."""
        self.needs_core: str | None = None
        """Set when the downloaded table needs a newer core (``min_core``): a repair asks to update."""
        self.table: TariffTable | None = None
        self.origin: str | None = None
        """"downloaded", "last_good" or "bundled"."""
        self.rejected: tuple[str, ...] = ()
        self.last_good: dict[str, Any] | None = None
        self.last_good_sha: str | None = None
        self.meta: dict[str, Any] | None = None
        self.checked_at: datetime | None = None
        self.last_error: str | None = None
        self._shipped: dict[str, Any] | None = None
        self._cache: dict[date, Tariffs] = {}
        # Own key for the format-2 table: the old store (format 1) would need a migration that HA
        # cannot do without code, and that stopped ZEPHYR from loading in 0.8.146 (0.8.148).
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.tariff_table_v2")
        self._old_store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}.tariff_table")

    def _supplier(self, options: Mapping[str, Any]) -> str:
        """The chosen supplier; none or own tariffs with a supplier's price sensor (Tibber …):
        that supplier (OPDRACHT-prijsbron-all-in-dubbel, new decision §4)."""
        chosen = options.get(CONF_TARIFF_SUPPLIER) or TARIFF_OWN
        self.from_sensor = False
        if chosen != TARIFF_OWN:
            return str(chosen)
        from .const import CONF_PRICE_ENTITY
        from .price_sources import table_supplier

        own = table_supplier(self.hass, options.get(CONF_PRICE_ENTITY))
        if own is None:
            return TARIFF_OWN
        self.from_sensor = True
        return own

    @property
    def core_supplier(self) -> str:
        return CUSTOM if self.supplier == TARIFF_OWN else self.supplier

    def apply_options(self, options: Mapping[str, Any]) -> None:
        """Supplier or margins changed without a reload (UI-7)."""
        self.supplier = self._supplier(options)
        self.user = user_values(options)
        self.fixed = fixed_values(options)
        self.offpeak_from = int(options.get(CONF_TARIFF_OFFPEAK_FROM) or 23)
        self.fixed_month = float(options.get(CONF_TARIFF_FIXED_MONTH) or 0.0)
        self.options = dict(options)
        self.grid_area = options.get(CONF_TARIFF_GRID_AREA) or None
        self._cache.clear()
        self._update_issue()

    def _choose(self, downloaded: dict[str, Any] | None) -> str:
        if self._shipped is None:
            raise RuntimeError("no shipped tariff table")
        choice = choose_table(downloaded, self.last_good, self._shipped, schema=False)
        self.table, self.origin, self.rejected = parse_table(choice.table), choice.origin, choice.rejected
        if downloaded is not None:
            self.needs_core = choice.needs_core
            self._update_core_issue()
        for reason in choice.rejected:
            LOGGER.info("Tariff table not used: %s", reason)
        self._cache.clear()
        return choice.origin

    async def async_start(self) -> Callable[[], None]:
        self._shipped = await self.hass.async_add_executor_job(load_shipped)
        await self._old_store.async_remove()  # the format-1 table of before P4
        try:
            stored = await self._store.async_load() or {}
        except Exception as err:  # a broken store must never block the start
            LOGGER.warning("Stored tariff table ignored: %s", err)
            stored = {}
        self._stored = dict(stored)
        self._warned = {str(x) for x in stored.get("warned_own") or []}
        self.last_good = stored.get("table")
        self.last_good_sha = stored.get("sha256")
        self.meta = stored.get("meta")
        if self._shipped is not None:
            self._choose(None)
        self._update_issue()
        unsubs: list[Callable[[], None]] = [
            async_track_time_interval(self.hass, self._on_day, CHECK_EVERY),
            async_call_later(self.hass, FIRST_FETCH_DELAY, self._on_day),
        ]

        def stop() -> None:
            for unsub in unsubs:
                unsub()

        return stop

    @callback
    def _on_day(self, _now: datetime) -> None:
        self._update_issue()
        self.hass.async_create_background_task(self.async_fetch(), "zephyr: check tariff table")

    async def async_fetch(self) -> bool:
        """Read meta.json; fetch the table only when it changed. False when that fails (reason in the diagnostics)."""
        session = async_get_clientsession(self.hass)
        self.checked_at = dt_util.utcnow()
        try:
            async with session.get(META_URL, timeout=aiohttp.ClientTimeout(total=20)) as response:
                response.raise_for_status()
                meta = json.loads(await response.text())
            if meta.get("format") != FORMAT:
                raise ValueError(f"format {meta.get('format')!r}, expected {FORMAT}")
            sha = str(meta.get("sha256") or "")
            if sha and sha == self.last_good_sha:
                self.meta, self.last_error = meta, None
                if self.origin != "last_good" and self.last_good is not None:
                    self._choose(None)
                return True
            async with session.get(TABLE_URL, timeout=aiohttp.ClientTimeout(total=20)) as response:
                response.raise_for_status()
                body = await response.read()
            if hashlib.sha256(body).hexdigest() != sha:
                raise ValueError("sha256 of tariffs.json differs from meta.json")
            data = json.loads(body)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            self.last_error = f"{type(err).__name__}: {err}"
            LOGGER.info("Tariff table not fetched: %s", self.last_error)
            return False
        if self._choose(data) != "downloaded":
            self.last_error = self.rejected[0] if self.rejected else "not used"
            return False
        self.last_good, self.last_good_sha, self.meta, self.last_error = data, sha, meta, None
        self._stored = {
            "table": data,
            "sha256": sha,
            "meta": meta,
            "fetched_at": dt_util.utcnow().isoformat(),
            "warned_own": sorted(self._warned),
        }
        await self._store.async_save(self._stored)
        self._update_issue()
        return True

    def tariffs_for(self, day: date) -> Tariffs:
        """The tariffs that apply on ``day``: the chosen supplier (or own margins) with the user's values."""
        cached = self._cache.get(day)
        if cached is not None:
            return cached
        tariffs: Tariffs | None = None
        if self.table is not None and self.supplier == TARIFF_FIXED and self.country() == "BE":
            # A fixed contract with Belgian rules is not in the core yet: no prices, a note.
            tariffs = Tariffs(fixed_month=self.fixed_month, source="fallback", missing=("country",), country="BE")
        elif self.table is not None and self.supplier == TARIFF_FIXED:
            tariffs = self.table.fixed_tariffs(day, self.fixed, self.offpeak_from, self.fixed_month)
            if tariffs is None:
                tariffs = Tariffs(fixed_month=self.fixed_month, source="fallback", missing=("supply",))
        elif self.table is not None:
            user = self._user_for(day)
            belgium = self.country() == "BE"
            if self.supplier == TARIFF_OWN:
                user.setdefault("markup_import", 0.0)
                user.setdefault("markup_export", 0.0)
                if belgium:
                    user.setdefault("factor", 1.0)
            tariffs = self.table.tariffs(self.core_supplier, day, user, self.fixed_month, self.grid_area, "BE" if belgium else None)
            if tariffs is None and (belgium or self.table.supplier_country(self.core_supplier) == "BE"):
                # Core 0.12: Belgian rules need the grid area, the factor and the import margin.
                field = self.table.be_missing(self.core_supplier, day, user, self.grid_area) or "grid_area"
                if field in ("factor", "markup_import") and self.supplier != TARIFF_OWN:
                    field = "supplier_values"  # the table has no amounts for this supplier yet (P5b-2)
                tariffs = Tariffs(fixed_month=self.fixed_month, source="fallback", missing=(field,), country="BE")
            elif tariffs is None:
                # The supplier publishes no import margin and the user has not filled it in (core 0.10: 14 suppliers).
                tariffs = Tariffs(fixed_month=self.fixed_month, source="fallback", missing=("markup_import",))
        if tariffs is None:
            tariffs = Tariffs(fixed_month=self.fixed_month, source="fallback")
        if len(self._cache) > 40:
            self._cache.clear()
        self._cache[day] = tariffs
        return tariffs

    def auto_fixed_month(self, day: date) -> float | None:
        """What *Vast per maand* is when left empty: in Belgium the supplier's fee + data management
        incl. VAT (core 0.12); None in the Netherlands (no amount then)."""
        if self.table is None or self.country() != "BE" or self.supplier == TARIFF_FIXED:
            return None
        user = self._user_for(day)
        if self.supplier == TARIFF_OWN:
            user.setdefault("markup_import", 0.0)
            user.setdefault("markup_export", 0.0)
            user.setdefault("factor", 1.0)
        tariffs = self.table.tariffs(self.core_supplier, day, user, 0.0, self.grid_area, "BE")
        return None if tariffs is None else round(tariffs.fixed_month, 2)

    def country(self) -> str:
        """The tariff country (stored, else of the supplier, else HA's; NL or BE)."""
        from .websocket_api import tariff_country

        return tariff_country(self.hass, self.options, self.table)

    def _user_for(self, day: date) -> dict[str, float]:
        """The own margins that count on ``day`` (OPDRACHT-eigen-tarieven-apart, 0.8.211).

        Own tariffs: all of them. A supplier from the table: only for a field the table has no
        value for (e.g. a feed-in fee not published yet); a field the table knows always uses the
        table, so an own amount kept from before cannot silently stay in force after a switch.
        The own amounts stay in the options either way."""
        if self.supplier == TARIFF_OWN or self.table is None:
            return dict(self.user)
        info = self.table.field_info(self.supplier, day)
        kept = {name: value for name, value in self.user.items() if (info.get(name) or {}).get("value") is None}
        ignored = sorted(set(self.user) - set(kept))
        self.ignored_own = ignored
        new = [name for name in ignored if f"{self.supplier}:{name}" not in self._warned]
        if new:
            # Once per supplier and field, also over restarts (the diagnostics keep showing it).
            LOGGER.warning(
                "Own amounts for %s no longer count with supplier %s (the table has them); choose own tariffs to use them",
                ", ".join(new),
                self.supplier,
            )
            self._warned.update(f"{self.supplier}:{name}" for name in new)
            self.hass.async_create_task(self._save_warned(), "zephyr: remember the own-tariff notice")
        return kept

    async def _save_warned(self) -> None:
        self._stored = {**self._stored, "warned_own": sorted(self._warned)}
        await self._store.async_save(self._stored)

    def field_info(self, day: date) -> dict[str, Any]:
        """Per margin: the table's value with source and check date (panel, P4 §6)."""
        if self.table is None or self.supplier in (TARIFF_OWN, TARIFF_FIXED):
            return {}
        return self.table.field_info(self.supplier, day)

    @callback
    def _update_issue(self) -> None:
        """P4 §7: a repair while the supplier does not publish a margin and the user has not filled it in."""
        missing = self.tariffs_for(dt_util.now().date()).missing if self.table is not None else ()
        blocking: dict[tuple[str, ...], str] = {
            ("country",): ISSUE_COUNTRY,
            ("grid_area",): ISSUE_GRID_AREA,
            ("supplier_values",): ISSUE_BE_VALUES,
        }
        chosen = blocking.get(tuple(missing)) if self.table is not None else None
        for issue in blocking.values():
            if issue != chosen:
                ir.async_delete_issue(self.hass, DOMAIN, issue)
        if chosen is not None and self.table is not None:
            for issue in (ISSUE_MISSING, ISSUE_CERTIFICATES, ISSUE_FIXED_FEE):
                ir.async_delete_issue(self.hass, DOMAIN, issue)
            name = self.table.data["suppliers"].get(self.supplier, {}).get("name") or self.supplier
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                chosen,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=chosen,
                translation_placeholders={"supplier": str(name)},
            )
            return
        if self.supplier == TARIFF_FIXED:
            name = "Vast of variabel contract"
        elif self.table is not None:
            name = str(self.table.data["suppliers"].get(self.supplier, {}).get("name") or self.supplier)
        else:
            name = self.supplier
        # Core 0.13 (BE): the certificates counted as 0, and no fixed fee in the costs per month.
        own = self.supplier == TARIFF_OWN
        for issue, needed in (
            (ISSUE_CERTIFICATES, "certificates_kwh" in missing and not own),
            (ISSUE_FIXED_FEE, "fixed_per_day" in missing and not own and not self.fixed_month),
        ):
            if needed:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key=issue,
                    translation_placeholders={"supplier": name},
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue)
        missing = tuple(m for m in missing if m not in ("certificates_kwh", "fixed_per_day"))
        if missing and not own:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_MISSING,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_MISSING,
                translation_placeholders={"supplier": name, "fields": ", ".join(missing)},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_MISSING)

    @callback
    def _update_core_issue(self) -> None:
        """A table that needs a newer core: ZEPHYR keeps calculating with the last good table."""
        if self.needs_core:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_CORE,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=ISSUE_CORE,
                translation_placeholders={"needs_core": self.needs_core},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_CORE)

    def diagnostics(self) -> dict[str, Any]:
        table = self.table
        today = dt_util.now().date()
        in_use = self.tariffs_for(today)
        return {
            "supplier": self.supplier,
            "user_values": sorted(self.user),
            "own_not_counted": self.ignored_own,
            "in_use": in_use.as_dict(),
            "table": None if table is None else {"updated": table.updated.isoformat(), "origin": self.origin},
            "core_version": CORE_VERSION,
            "needs_core": self.needs_core,
            "fixed": None if self.supplier != TARIFF_FIXED else {k: v is not None for k, v in self.fixed.items()},
            "meta": self.meta,
            "rejected": list(self.rejected),
            "checked_at": None if self.checked_at is None else self.checked_at.isoformat(),
            "last_error": self.last_error,
        }
