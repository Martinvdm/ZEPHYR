"""Tariff table (format 2): loading, validation and value lookup.

Pure Python, no Home Assistant imports.

Rules (opdracht par. 7):
- A table is only used after it passes the JSON Schema. ``jsonschema`` is
  optional: without it (e.g. in Home Assistant) only basic structure checks
  run; the full schema check runs in the CI of energieprijzen-nl-be before
  publication.
- Order of preference: downloaded table, last good table, bundled table
  (the copy shipped with the consumer, e.g. ZEPHYR).
- A value of ``null`` means "unknown": the user fills it in. A value the
  user entered always wins over the table.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from . import __version__

SCHEMA_PATH = Path(__file__).resolve().parent / "tariffs.schema.json"


class TableInvalid(ValueError):
    """The table does not pass the schema."""


class TableTooNew(TableInvalid):
    """The table needs a newer core (``min_core``) than this copy."""


def _version(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def required_core(table: Any) -> str | None:
    """The ``min_core`` of a table, or None if it states none."""
    if isinstance(table, dict) and isinstance(table.get("min_core"), str):
        return table["min_core"]
    return None


def core_supports(table: Any, version: str = __version__) -> bool:
    """True if this core (``version``) is new enough for the table."""
    need = required_core(table)
    if need is None:
        return True
    try:
        return _version(need) <= _version(version)
    except ValueError:
        return False


class WrongCountry(LookupError):
    """The supplier belongs to another country than the rules asked for.

    Prevents computing a Belgian supplier with the Dutch rules (or the
    other way round). Raised by ``pricing.resolve_rates``.
    """

    def __init__(self, supplier: str, supplier_country: str, country: str) -> None:
        super().__init__(f"{supplier} is {supplier_country}, not {country}")
        self.supplier = supplier
        self.supplier_country = supplier_country
        self.country = country


class ValueMissing(LookupError):
    """A required value is unknown in the table and not entered by the user."""

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


def _load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


_VALIDATOR: Any = None


def schema_available() -> bool:
    """True if ``jsonschema`` is installed (full schema check possible)."""
    try:
        import jsonschema  # noqa: F401
    except ImportError:
        return False
    return True


def basic_errors(table: Any) -> list[str]:
    """Structure checks that need no extra package."""
    if not isinstance(table, dict):
        return ["<root>: not an object"]
    errors: list[str] = []
    if not core_supports(table):
        # Checked first: a newer table may hold fields this core's schema
        # does not know yet. Update the core instead of using the table.
        return [f"min_core: table needs core {required_core(table)}, this is {__version__}; update the core"]
    if table.get("format") != 2:
        errors.append(f"format: expected 2, got {table.get('format')!r}")
    countries = table.get("countries")
    if not isinstance(countries, dict) or not isinstance(countries.get("NL"), dict):
        errors.append("countries/NL: missing")
    suppliers = table.get("suppliers")
    if not isinstance(suppliers, dict) or not suppliers:
        errors.append("suppliers: missing or empty")
    else:
        for sid, s in suppliers.items():
            periods = ((s or {}).get("contracts") or {}).get("dynamic", {}).get("periods")
            if not isinstance(periods, list) or not periods:
                errors.append(f"suppliers/{sid}/contracts/dynamic/periods: missing or empty")
    return errors


def _schema_errors(table: Any) -> list[str]:
    global _VALIDATOR
    if _VALIDATOR is None:
        from jsonschema import Draft202012Validator

        _VALIDATOR = Draft202012Validator(_load_schema())
    return [
        f"{'/'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
        for err in sorted(_VALIDATOR.iter_errors(table), key=lambda e: list(e.absolute_path))
    ]


def validation_errors(table: Any, *, schema: bool | None = None) -> list[str]:
    """All errors, as readable strings. Empty list = valid.

    ``schema``: True = full JSON Schema (needs jsonschema), False = basic
    checks only, None = full schema if jsonschema is installed, else basic.
    """
    if schema is None:
        schema = schema_available()
    errors = basic_errors(table)
    if schema and not errors:
        errors = _schema_errors(table)
    return errors


def validate(table: Any, *, schema: bool | None = None) -> dict[str, Any]:
    """Return the table if valid, else raise TableInvalid."""
    errors = validation_errors(table, schema=schema)
    if errors:
        cls = TableInvalid if core_supports(table) else TableTooNew
        raise cls("; ".join(errors[:5]))
    return table


def load_table(path: str | Path, *, schema: bool | None = None) -> dict[str, Any]:
    """Load a table from a file and validate it (raises TableInvalid)."""
    return validate(json.loads(Path(path).read_text(encoding="utf-8")), schema=schema)


@dataclass(frozen=True)
class TableChoice:
    table: dict[str, Any]
    origin: str  # "downloaded" | "last_good" | "bundled"
    rejected: tuple[str, ...] = ()
    # Set when a rejected table needs a newer core: the consumer can tell
    # the user to update (the chosen table is still valid, just older).
    needs_core: str | None = None


def choose_table(
    downloaded: Any | None,
    last_good: Any | None,
    bundled: dict[str, Any],
    *,
    schema: bool | None = None,
) -> TableChoice:
    """Pick the first valid table: downloaded, last good, bundled."""
    rejected: list[str] = []
    needs: str | None = None
    for origin, candidate in (("downloaded", downloaded), ("last_good", last_good)):
        if candidate is None:
            continue
        errors = validation_errors(candidate, schema=schema)
        if not errors:
            return TableChoice(candidate, origin, tuple(rejected), needs)
        rejected.append(f"{origin}: {errors[0]}")
        if needs is None and not core_supports(candidate):
            needs = required_core(candidate)
    return TableChoice(validate(bundled, schema=schema), "bundled", tuple(rejected), needs)


# --- Value lookup ----------------------------------------------------------


def active_period(periods: Iterable[dict[str, Any]], on: date) -> dict[str, Any] | None:
    """The period with the latest ``from`` that is not after ``on``."""
    best: dict[str, Any] | None = None
    for p in periods:
        start = date.fromisoformat(p["from"])
        if start <= on and (best is None or start > date.fromisoformat(best["from"])):
            best = p
    return best


def resolve(
    field: str,
    tariff_value: dict[str, Any] | None,
    user_value: float | None = None,
) -> float:
    """Value to use for ``field``.

    The user's own value wins. Otherwise the table value. If the table has
    no value (missing or ``null``) and the user entered nothing, raise
    ValueMissing so the config flow can ask for it.
    """
    if user_value is not None:
        return float(user_value)
    if tariff_value is None or tariff_value.get("value") is None:
        raise ValueMissing(field)
    return float(tariff_value["value"])


def missing_fields(period: dict[str, Any], fields: Iterable[str]) -> list[str]:
    """Fields of a period that are unknown in the table (absent or null)."""
    out = []
    for f in fields:
        tv = period.get(f)
        if tv is None or tv.get("value") is None:
            out.append(f)
    return out
