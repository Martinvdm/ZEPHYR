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

from .costs import Tariffs
from .vendor.energieprijzen_core.pricing import resolve_rates
from .vendor.energieprijzen_core.tariff_table import TableInvalid, ValueMissing, active_period, validation_errors

CUSTOM: Final = "custom"
"""Supplier id for own values only (any id not in the table works the same)."""
USER_FIELDS: Final = ("markup_import", "markup_export", "markup_export_in_saldo")
"""Fields the user may override, €/kWh excl. VAT."""

TableError = TableInvalid


def basic_check(data: Any) -> list[str]:
    """Structure checks without ``jsonschema`` (the full schema runs in energieprijzen-nl-be's CI)."""
    return validation_errors(data, schema=False)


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
    ) -> Tariffs | None:
        """Rates of ``supplier`` on ``day`` with the user's overrides; None when the import
        margin is unknown and not entered (only possible for ``custom`` without a value)."""
        values = {k: float(v) for k, v in (user or {}).items() if k in USER_FIELDS and v is not None}
        s = self.data["suppliers"].get(supplier)
        on = day
        if s is not None and active_period(s["contracts"]["dynamic"]["periods"], day) is None:
            # Before the supplier's first period in the table (e.g. older quarters): its earliest values.
            on = min(date.fromisoformat(p["from"]) for p in s["contracts"]["dynamic"]["periods"])
        try:
            rates = resolve_rates(self.data, supplier, on, values)
        except ValueMissing:
            return None
        name = self.data["suppliers"].get(supplier, {}).get("name") or supplier
        return Tariffs(
            energy_tax=rates.energy_tax,
            vat=round(rates.vat_rate * 100, 6),
            markup_import=rates.markup_import,
            markup_export=rates.markup_export,
            markup_export_in_saldo=rates.markup_export_in_saldo,
            solar_bonus=round(rates.solar_bonus * 100, 6),
            bonus_base=rates.bonus_base,
            bonus_window=rates.bonus_window,
            export_vat=rates.export_vat,
            fixed_month=fixed_month,
            saldering_until=self.saldering_until(),  # by quarter start, not by ``on``
            resolution_minutes=rates.resolution_minutes,
            source=f"{name} (table {self.updated.isoformat()})",
            missing=rates.missing,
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
