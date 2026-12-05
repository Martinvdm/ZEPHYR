"""The central tariff table (format 2) as ZEPHYR uses it (P4, B28).

The table and the all-in rules come from ``energieprijzen-nl-be``; ZEPHYR vendors its core
(``core/vendor/energieprijzen_core``) and only turns the resolved rates of one day into
:class:`~.costs.Tariffs`. Every supplier field can be overridden by the user (``user``,
€/kWh excl. VAT); without an override the table value applies. No blocking on unverified
values (B28 as a block is dropped).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Final

from .costs import FixedAmounts, Tariffs
from .vendor.energieprijzen_core.contract import to_excl_vat
from .vendor.energieprijzen_core.pricing import country_rates, resolve_rates
from .vendor.energieprijzen_core.tariff_table import TableInvalid, ValueMissing, WrongCountry, active_period, validation_errors

CUSTOM: Final = "custom"
"""Supplier id for own values only (any id not in the table works the same)."""
USER_FIELDS: Final = ("markup_import", "markup_export", "markup_export_in_saldo", "factor", "factor_export", "certificates_kwh")
"""Fields the user may override, €/kWh excl. VAT."""

TableError = TableInvalid


def basic_check(data: Any) -> list[str]:
    """Structure checks without ``jsonschema`` (the full schema runs in energieprijzen-nl-be's CI)."""
    return validation_errors(data, schema=False)


POPULAR: Final = frozenset(
    {
        *("frank_energie", "tibber", "zonneplan", "anwb_energie", "energyzero", "vattenfall", "eneco", "essent"),
        *("engie_be", "luminus", "eneco_be", "totalenergies", "mega_be", "frank_energie_be"),
    }
)
SUPPORTED_COUNTRIES: Final = frozenset({"NL", "BE"})
"""Countries ZEPHYR has the all-in rules for (BE since core 0.12, P5b-1)."""
"""The best-known suppliers, first in the panel's list unless the table says otherwise (``popular``)."""


@dataclass(frozen=True, slots=True)
class TariffTable:
    data: dict[str, Any]

    @property
    def updated(self) -> date:
        return date.fromisoformat(str(self.data.get("updated", "2000-01-01")))

    def choices(self) -> list[tuple[str, str]]:
        """(id, name) of the NL suppliers, by name."""
        out = [(sid, str(s.get("name") or sid)) for sid, s in self.data["suppliers"].items() if s.get("country", "NL") == "NL"]
        return sorted(out, key=lambda c: c[1].lower())

    def supplier_choices(self) -> list[dict[str, Any]]:
        """OPDRACHT-tarieven-land-netgebied: every supplier with its country, by name."""
        out = []
        for sid, s in self.data["suppliers"].items():
            contracts = s.get("contracts") or {}
            kind = next((k for k in ("dynamic", "fixed", "variable") if k in contracts), None)
            item: dict[str, Any] = {"value": sid, "label": str(s.get("name") or sid), "country": s.get("country", "NL")}
            item["popular"] = bool(s.get("popular", sid in POPULAR))
            if kind is not None:
                item["kind"] = kind
            out.append(item)
        return sorted(out, key=lambda c: c["label"].lower())

    def supplier_country(self, supplier: str) -> str | None:
        s = self.data["suppliers"].get(supplier)
        return None if s is None else str(s.get("country", "NL"))

    def grid_areas(self) -> dict[str, list[dict[str, str]]]:
        """Belgian grid areas per region (``countries.BE.regions.*.grid_areas``)."""
        regions = (self.data.get("countries", {}).get("BE") or {}).get("regions") or {}
        out: dict[str, list[dict[str, str]]] = {}
        for region, data in regions.items():
            areas = (data or {}).get("grid_areas") or {}
            out[region] = sorted(
                ({"value": key, "label": str(a.get("name") or key), "operator": str(a.get("operator") or "")} for key, a in areas.items()),
                key=lambda a: a["label"].lower(),
            )
        return out

    def grid_area_region(self, area: str) -> str | None:
        for region, areas in self.grid_areas().items():
            if any(a["value"] == area for a in areas):
                return region
        return None

    def capacity_tariff(self, area: str, day: date) -> dict[str, Any] | None:
        """The capacity tariff of ``area`` on ``day``: €/kW per year and the minimum kW; None without one."""
        region = self.grid_area_region(area)
        if region is None:
            return None
        data = self.data["countries"]["BE"]["regions"][region]["grid_areas"][area]
        period = active_period(data.get("capacity_tariff") or [], day)
        if period is None:
            return None
        rate, minimum = period["eur_per_kw_year"], period["min_kw"]
        return {
            "eur_per_kw_year": float(rate["value"]),
            "incl_vat": bool(rate.get("source_incl_vat", False)),
            "min_kw": float(minimum["value"]),
            "from": period["from"],
            "basis": period.get("basis"),
            "area": str(data.get("name") or area),
            "source": rate.get("source"),
        }

    def unsupported(self, supplier: str) -> bool:
        """A supplier of a country without rules yet (Belgium until P5b): no prices, a note instead."""
        country = self.supplier_country(supplier)
        return country is not None and country not in SUPPORTED_COUNTRIES

    def has(self, supplier: str) -> bool:
        return supplier in self.data["suppliers"]

    def saldering_until(self) -> date:
        value = self.data["countries"]["NL"].get("saldering_until")
        return date.fromisoformat(value) if value else date.max

    def tariffs(
        self,
        supplier: str,
        day: date,
        user: Mapping[str, float] | None = None,
        fixed_month: float = 0.0,
        grid_area: str | None = None,
        country: str | None = None,
    ) -> Tariffs | None:
        """Rates of ``supplier`` on ``day`` with the user's overrides; None when the import
        margin is unknown and not entered (only possible for ``custom`` without a value).
        A Belgian supplier needs ``grid_area`` (core 0.12): None without it."""
        values = {k: float(v) for k, v in (user or {}).items() if k in USER_FIELDS and v is not None}
        s = self.data["suppliers"].get(supplier)
        if (s is not None and s.get("country") == "BE") or (s is None and country == "BE"):
            return self._be_tariffs(supplier, day, values, fixed_month, grid_area)
        values = {k: v for k, v in values.items() if k not in ("factor", "factor_export", "certificates_kwh")}
        on = day
        if s is not None and active_period(s["contracts"]["dynamic"]["periods"], day) is None:
            # Before the supplier's first period in the table (e.g. older quarters): its earliest values.
            on = min(date.fromisoformat(p["from"]) for p in s["contracts"]["dynamic"]["periods"])
        try:
            rates = resolve_rates(self.data, supplier, on, values)
        except (ValueMissing, WrongCountry):
            # WrongCountry (core 0.11): a Belgian supplier is never computed with the NL rules.
            return None
        name = self.data["suppliers"].get(supplier, {}).get("name") or supplier
        return Tariffs(
            energy_tax=rates.energy_tax,
            vat=round(rates.vat_rate * 100, 6),
            markup_import=rates.markup_import,
            markup_export=rates.markup_export,
            markup_export_in_saldo=rates.markup_export_in_saldo,
            solar_bonus=round(rates.solar_bonus * 100, 6),
            solar_bonus_max=rates.solar_bonus_max,
            bonus_base=rates.bonus_base,
            bonus_window=rates.bonus_window,
            export_vat=rates.export_vat,
            fixed_month=fixed_month,
            saldering_until=self.saldering_until(),  # by quarter start, not by ``on``
            resolution_minutes=rates.resolution_minutes,
            source=f"{name} (table {self.updated.isoformat()})",
            missing=rates.missing,
        )

    def _be_tariffs(self, supplier: str, day: date, values: dict[str, float], fixed_month: float, grid_area: str | None) -> Tariffs | None:
        """Core 0.12 (P5b-1): Belgian rules in a Flemish grid area. No net metering; the fixed
        costs per month are the user's, else the supplier's fee + data management, incl. VAT."""
        s = self.data["suppliers"].get(supplier) or {}
        periods = (s.get("contracts") or {}).get("dynamic", {}).get("periods") or []
        on = day if not periods or active_period(periods, day) is not None else min(date.fromisoformat(p["from"]) for p in periods)
        try:
            rates = resolve_rates(self.data, supplier, on, values, country="BE", grid_area=grid_area)
        except ValueMissing:
            return None
        if not fixed_month:
            per_year = (rates.fixed_per_day or 0.0) * 365 + rates.data_management_per_year
            fixed_month = round(per_year / 12 * (1 + rates.vat_rate), 4)
        name = s.get("name") or supplier
        return Tariffs(
            energy_tax=0.0,
            vat=round(rates.vat_rate * 100, 6),
            markup_import=rates.markup_import,
            markup_export=rates.markup_export,
            markup_export_in_saldo=None,
            solar_bonus=0.0,
            fixed_month=fixed_month,
            saldering_until=date.min,  # no net metering in Belgium (digital meter)
            resolution_minutes=rates.resolution_minutes,
            source=f"{name} (table {self.updated.isoformat()})",
            missing=rates.missing,
            country="BE",
            factor=rates.factor,
            factor_export=rates.factor_export,
            network=rates.network,
            levies=rates.levies,
            certificates_kwh=rates.certificates,
            grid_area=rates.grid_area,
        )

    def be_missing(self, supplier: str, day: date, user: Mapping[str, float] | None, grid_area: str | None) -> str | None:
        """Why a Belgian supplier gives no prices: the field the core misses (``grid_area``, ``factor``, …)."""
        values = {k: float(v) for k, v in (user or {}).items() if k in USER_FIELDS and v is not None}
        try:
            resolve_rates(self.data, supplier, day, values, country="BE", grid_area=grid_area)
        except ValueMissing as err:
            return str(getattr(err, "field", None) or err)
        return None

    def fixed_tariffs(
        self, day: date, amounts_incl_vat: Mapping[str, float | None], offpeak_from: int = 23, fixed_month: float = 0.0
    ) -> Tariffs | None:
        """A fixed or variable contract (V18): the user's amounts per kWh as on the tariff sheet,
        **incl. VAT** (supply, off-peak, export costs; converted with the day's VAT) and the feed-in as
        received. Energy tax, VAT and net metering from the table. None without a supply rate."""
        supply = amounts_incl_vat.get("supply")
        if supply is None:
            return None
        vat, energy_tax, _saldering, _meta = country_rates(self.data, day)

        def excl(value: float | None) -> float | None:
            return None if value is None else to_excl_vat(float(value), source_incl_vat=True, vat_rate=vat)

        feed_in = amounts_incl_vat.get("feed_in")
        amounts = FixedAmounts(
            supply=float(excl(supply) or 0.0),
            supply_offpeak=excl(amounts_incl_vat.get("supply_offpeak")),
            feed_in=None if feed_in is None else float(feed_in),
            feed_in_cost=float(excl(amounts_incl_vat.get("feed_in_cost")) or 0.0),
        )
        return Tariffs(
            energy_tax=energy_tax,
            vat=round(vat * 100, 6),
            markup_import=0.0,
            markup_export=None,
            fixed_month=fixed_month,
            saldering_until=self.saldering_until(),
            source=f"fixed contract (table {self.updated.isoformat()})",
            missing=("feed_in",) if feed_in is None else (),
            fixed=amounts,
            offpeak_from=offpeak_from,
        )

    def field_info(self, supplier: str, day: date) -> dict[str, Any]:
        """Per user field the table value as entered, whether incl. VAT, source and check date
        (for the panel: the default with where it comes from). None values: not published."""
        s = self.data["suppliers"].get(supplier)
        period = active_period(s["contracts"]["dynamic"]["periods"], day) if s else None
        out: dict[str, Any] = {}
        for name in USER_FIELDS:
            tv = (period or {}).get(name)
            out[name] = (
                None
                if tv is None
                else {
                    "value": tv.get("value"),
                    "incl_vat": bool(tv.get("source_incl_vat")),
                    "source": tv.get("source"),
                    "checked": tv.get("checked"),
                    "verified": bool(tv.get("verified")),
                }
            )
        return out


def parse_table(data: Any) -> TariffTable:
    errors = basic_check(data)
    if errors:
        raise TableInvalid(errors[0])
    return TariffTable(data)


QUARTER: Final = timedelta(minutes=15)


def billed_market(start: datetime, market: float, resolution_minutes: int, lookup: Callable[[datetime], float | None]) -> float:
    """The market price the supplier bills for the quarter at ``start``: the quarter's own
    price, or for an hourly supplier the average of the hour's quarters that are known."""
    if resolution_minutes != 60:
        return market
    hour = start.replace(minute=0, second=0, microsecond=0)
    prices = [market if hour + i * QUARTER == start else lookup(hour + i * QUARTER) for i in range(4)]
    known = [p for p in prices if p is not None]
    return sum(known) / len(known) if known else market
