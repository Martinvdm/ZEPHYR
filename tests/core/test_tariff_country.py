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


def test_the_shipped_table_has_no_belgium_yet() -> None:
    table = TariffTable(json.loads(SHIPPED.read_text()))
    assert table.grid_areas() == {}
