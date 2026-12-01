"""ENTSO-E Transparency Platform: day-ahead prices (documentType A44).

Not used by the central table (variant A); kept for a possible variant B.
Pure Python. Builds the request parameters and parses the XML answer.
Based on the public API description of the Transparency Platform only.

- Endpoint: https://web-api.tp.entsoe.eu/api
- periodStart/periodEnd: yyyyMMddHHmm in UTC.
- Prices are EUR/MWh; we return EUR/kWh.
- A Period may omit positions whose price equals the previous one
  (curveType A03); missing positions repeat the last known price.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from .contract import MarketPrice

API_URL = "https://web-api.tp.entsoe.eu/api"

BIDDING_ZONES = {
    "NL": "10YNL----------L",
    "BE": "10YBE----------2",
}

_DURATION = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?$")


class EntsoeError(Exception):
    """The API answered with an error document."""


class EntsoeAuthError(EntsoeError):
    """Token missing or invalid (HTTP 401)."""


def request_params(token: str, country: str, start: datetime, end: datetime) -> dict[str, str]:
    """Query parameters for day-ahead prices between start and end (aware)."""
    zone = BIDDING_ZONES[country]
    fmt = "%Y%m%d%H%M"
    return {
        "securityToken": token,
        "documentType": "A44",
        "in_Domain": zone,
        "out_Domain": zone,
        "periodStart": start.astimezone(timezone.utc).strftime(fmt),
        "periodEnd": end.astimezone(timezone.utc).strftime(fmt),
    }


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child(el: ET.Element, name: str) -> ET.Element | None:
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _children(el: ET.Element, name: str) -> list[ET.Element]:
    return [c for c in el if _local(c.tag) == name]


def _text(el: ET.Element | None, name: str) -> str | None:
    if el is None:
        return None
    c = _child(el, name)
    return c.text.strip() if c is not None and c.text else None


def _parse_time(value: str) -> datetime:
    # e.g. 2026-11-29T23:00Z
    value = value.replace("Z", "+00:00")
    return datetime.fromisoformat(value)


def _parse_resolution(value: str) -> timedelta:
    m = _DURATION.match(value)
    if not m or not (m.group(1) or m.group(2)):
        raise EntsoeError(f"unsupported resolution {value!r}")
    return timedelta(hours=int(m.group(1) or 0), minutes=int(m.group(2) or 0))


def parse_day_ahead(xml_text: str) -> list[MarketPrice]:
    """Parse a Publication_MarketDocument into sorted, de-duplicated prices.

    An Acknowledgement_MarketDocument with reason 999 (no data) gives an
    empty list; any other acknowledgement raises EntsoeError.
    """
    root = ET.fromstring(xml_text)
    if _local(root.tag) == "Acknowledgement_MarketDocument":
        reason = _child(root, "Reason")
        code = _text(reason, "code")
        text = _text(reason, "text") or ""
        if code == "999":
            return []
        raise EntsoeError(f"{code}: {text}")

    prices: dict[datetime, MarketPrice] = {}
    for ts in _children(root, "TimeSeries"):
        for period in _children(ts, "Period"):
            interval = _child(period, "timeInterval")
            p_start = _parse_time(_text(interval, "start") or "")
            p_end = _parse_time(_text(interval, "end") or "")
            step = _parse_resolution(_text(period, "resolution") or "")
            count = int((p_end - p_start) / step)

            by_pos: dict[int, float] = {}
            for point in _children(period, "Point"):
                pos = int(_text(point, "position") or 0)
                amount = _text(point, "price.amount")
                if pos and amount is not None:
                    by_pos[pos] = float(amount)
            if not by_pos:
                continue

            last: float | None = None
            for pos in range(1, count + 1):
                if pos in by_pos:
                    last = by_pos[pos]
                if last is None:
                    continue
                start = p_start + (pos - 1) * step
                # First series wins when series overlap.
                prices.setdefault(start, MarketPrice(start, start + step, last / 1000.0))

    return [prices[k] for k in sorted(prices)]
