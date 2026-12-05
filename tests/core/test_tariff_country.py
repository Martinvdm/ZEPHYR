"""OPDRACHT-tarieven-land-netgebied: country per supplier, Belgian grid areas and the capacity tariff."""

from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path
from typing import Any

from zephyr_core.tariff_table import TariffTable

SHIPPED = Path(__file__).parents[2] / "custom_components/zephyr/data/tariffs.json"


def _value(v: float) -> dict[str, Any]:
    return {
        "value": v,
        "unit": "EUR",
        "source": "https://example.invalid",
        "checked": "2026-12-01",
        "verified": False,
        "source_incl_vat": False,
    }


def belgian_table() -> dict[str, Any]:
    data = copy.deepcopy(json.loads(SHIPPED.read_text()))
    data["countries"]["BE"] = {
        "regions": {
            "VL": {
                "grid_areas": {
                    "fluvius_halle_vilvoorde": {
                        "name": "Fluvius Halle-Vilvoorde",
                        "operator": "Fluvius",
                        "capacity_tariff": [
                            {
                                "from": "2026-01-01",
                                "eur_per_kw_year": _value(59.1),
                                "min_kw": _value(2.5),
                                "basis": "average of 12 monthly peaks",
                            }
                        ],
                    },
                    "fluvius_antwerpen": {"name": "Fluvius Antwerpen", "operator": "Fluvius"},
                }
            },
            "WAL": {"grid_areas": {"ores_namur": {"name": "ORES Namur", "operator": "ORES"}}},
        }
    }
    data["suppliers"]["be_dynamic"] = copy.deepcopy(data["suppliers"]["frank_energie"]) | {"name": "Een Belgische", "country": "BE"}
    return data


def test_choices_have_the_country_and_popularity() -> None:
    table = TariffTable(belgian_table())
    choices = {c["value"]: c for c in table.supplier_choices()}
    assert choices["frank_energie"]["country"] == "NL" and choices["frank_energie"]["popular"] is True
    assert choices["frank_energie"]["kind"] == "dynamic"
    assert choices["be_dynamic"]["country"] == "BE" and choices["be_dynamic"]["popular"] is False
    assert table.supplier_country("be_dynamic") == "BE" and table.supplier_country("nope") is None


def test_grid_areas_and_capacity_tariff() -> None:
    table = TariffTable(belgian_table())
    areas = table.grid_areas()
    assert [a["label"] for a in areas["VL"]] == ["Fluvius Antwerpen", "Fluvius Halle-Vilvoorde"]
    assert areas["WAL"][0] == {"value": "ores_namur", "label": "ORES Namur", "operator": "ORES"}
    assert table.grid_area_region("ores_namur") == "WAL"
    tariff = table.capacity_tariff("fluvius_halle_vilvoorde", date(2026, 12, 5))
    assert tariff is not None
    assert (tariff["eur_per_kw_year"], tariff["min_kw"], tariff["from"]) == (59.1, 2.5, "2026-01-01")
    assert tariff["area"] == "Fluvius Halle-Vilvoorde"
    assert table.capacity_tariff("fluvius_halle_vilvoorde", date(2025, 6, 1)) is None  # before the first period
    assert table.capacity_tariff("fluvius_antwerpen", date(2026, 12, 5)) is None
    assert table.capacity_tariff("unknown", date(2026, 12, 5)) is None


def test_the_shipped_table_has_flanders_with_the_capacity_tariff_per_period() -> None:
    """Core 0.11 / P5a: eight Fluvius areas; the period with the last ``from`` up to the day counts, excl. VAT."""
    table = TariffTable(json.loads(SHIPPED.read_text()))
    areas = table.grid_areas()
    assert len(areas["VL"]) == 8 and all(a["operator"] == "Fluvius" for a in areas["VL"])
    west_2026 = table.capacity_tariff("fluvius_west", date(2026, 12, 15))
    west_2027 = table.capacity_tariff("fluvius_west", date(2027, 1, 15))
    assert west_2026 is not None and west_2027 is not None
    assert west_2026["eur_per_kw_year"] == 57.0995726 and west_2026["incl_vat"] is False
    assert west_2027["eur_per_kw_year"] == 62.4539829 and west_2027["from"] == "2027-01-01"


def test_a_belgian_supplier_needs_the_grid_area() -> None:
    """Core 0.12 (P5b-1): Belgian rules with the grid area; WrongCountry stays for the NL rules."""
    import pytest

    from zephyr_core.vendor.energieprijzen_core.pricing import resolve_rates
    from zephyr_core.vendor.energieprijzen_core.tariff_table import WrongCountry

    data = json.loads(SHIPPED.read_text())
    with pytest.raises(WrongCountry):
        resolve_rates(data, "eneco_be", date(2026, 12, 15))
    table = TariffTable(data)
    assert table.tariffs("eneco_be", date(2026, 12, 15)) is None  # no grid area
    assert table.be_missing("eneco_be", date(2026, 12, 15), None, None) == "grid_area"
    t = table.tariffs("eneco_be", date(2026, 12, 15), grid_area="fluvius_west")
    assert t is not None and t.country == "BE" and t.vat == 6.0 and t.energy_tax == 0.0
    assert t.factor == 1.02 and t.factor_export == 1.0 and t.network > 0 and t.levies > 0
    assert t.saldering_until == date.min and t.fixed_month > 0  # data management (+ fee) incl. VAT
    # Own tariffs in Belgium: Belgian rules with the user's factor and margins.
    own = table.tariffs(
        "custom", date(2026, 12, 15), {"markup_import": 0.02, "markup_export": -0.01, "factor": 1.0}, 0.0, "fluvius_west", "BE"
    )
    assert own is not None and own.country == "BE" and own.markup_import == 0.02
    assert not table.unsupported("eneco_be") and not table.unsupported("frank_energie")
    popular = {c["value"] for c in table.supplier_choices() if c["popular"]}
    assert {"engie_be", "luminus", "eneco_be", "totalenergies", "mega_be", "frank_energie_be"} <= popular


def test_certificates_count_in_the_belgian_import_price() -> None:
    """Core 0.13: the supplier's green power and CHP contribution, from the table or the user."""
    import pytest

    table = TariffTable(json.loads(SHIPPED.read_text()))
    t = table.tariffs("energie_be", date(2026, 12, 15), grid_area="fluvius_imewo")
    assert t is not None and t.certificates_kwh == pytest.approx(0.0147, abs=1e-4) and "certificates_kwh" not in t.missing
    own = table.tariffs("energie_be", date(2026, 12, 15), {"certificates_kwh": 0.02}, grid_area="fluvius_imewo")
    assert own is not None and own.certificates_kwh == 0.02
    assert own.buy(0.1) - t.buy(0.1) == pytest.approx((0.02 - t.certificates_kwh) * 1.06, abs=1e-9)
    # Own tariffs in Belgium without the field: counted as 0 and listed as missing.
    bare = table.tariffs(
        "custom", date(2026, 12, 15), {"markup_import": 0.0, "markup_export": 0.0, "factor": 1.0}, 0.0, "fluvius_imewo", "BE"
    )
    assert bare is not None and bare.certificates_kwh == 0.0 and "certificates_kwh" in bare.missing
