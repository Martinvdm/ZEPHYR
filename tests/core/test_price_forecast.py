"""Price forecast from jeroen.nl (OPDRACHT-prijsvoorspelling-jeroen).

The fixture is made up with the shape of the ha-jeroen-nl sensor (28-11-2026): the real
forecast may only be used privately, so it is not in this public repository.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from zephyr_core.price_forecast import QUARTER, VALUE_LOW, VALUE_MID, extend_markets, parse_forecast, stale

TZ = ZoneInfo("Europe/Amsterdam")
Q = timedelta(minutes=15)


def _attrs(
    first_forecast: datetime, quarters: int, made: str = "2026-11-28T04:00:00+01:00", unit: str = "€/kWh", band: bool = True
) -> dict:
    rows = []
    t = first_forecast - 8 * Q
    for _ in range(8):  # fixed quarters before the forecast
        rows.append({"start": t.isoformat(), "end": (t + Q).isoformat(), "price": 0.36, "market": 0.19})
        t += Q
    for i in range(quarters):
        row = {"start": t.isoformat(), "end": (t + Q).isoformat(), "price": 0.40, "market": 0.20 + 0.001 * i, "forecast": True}
        if band:
            row.update({"low": 0.17 + 0.001 * i, "high": 0.26 + 0.001 * i})
        rows.append(row)
        t += Q
    return {"prices": rows, "forecast_made": made, "unit_of_measurement": unit}


def _markets(start: datetime, end: datetime, pattern_until: datetime | None = None) -> list[tuple[datetime, float, bool]]:
    out = []
    t = start
    while t < end:
        out.append((t, 0.18, False))
        t += Q
    while pattern_until is not None and t < pattern_until:
        out.append((t, 0.18, True))
        t += Q
    return out


NOW = datetime(2026, 11, 28, 14, 0, tzinfo=UTC)
KNOWN_END = datetime(2026, 11, 29, 23, 0, tzinfo=UTC)  # local midnight 29→30-11


def test_reads_only_forecast_quarters_and_units() -> None:
    f = parse_forecast("0.36", _attrs(KNOWN_END, 96))
    assert len(f.slots) == 96 and f.slots[0].start == KNOWN_END and f.slots[0].band
    assert f.slots[0].market == pytest.approx(0.20) and f.slots[0].low == pytest.approx(0.17)
    mwh = parse_forecast("360", _attrs(KNOWN_END, 4, unit="EUR/MWh"))
    assert mwh.slots[0].market == pytest.approx(0.0002)
    cents = parse_forecast("36", _attrs(KNOWN_END, 4, unit="ct/kWh"))
    assert cents.slots[0].market == pytest.approx(0.002)
    plain = parse_forecast("0.36", _attrs(KNOWN_END, 4, band=False))
    assert plain.slots[0].low == plain.slots[0].market and plain.issues


def test_unreadable_sensor_is_flagged_but_unavailable_is_not() -> None:
    assert parse_forecast("0.36", {}).readable is False
    assert parse_forecast("unavailable", {}).readable is True


def test_extends_after_nord_pool_for_the_chosen_days() -> None:
    f = parse_forecast("0.36", _attrs(KNOWN_END, 2 * 96))
    markets = _markets(NOW, KNOWN_END)
    one = extend_markets(markets, f, NOW, TZ, 1, VALUE_LOW)
    assert one.reason is None and len(one.used) == 96  # Monday 30-11, local
    assert one.markets[-1][2] is True and one.markets[len(markets)][1] == pytest.approx(0.17)
    two = extend_markets(markets, f, NOW, TZ, 2, VALUE_MID)
    assert len(two.used) == 192 and two.markets[len(markets)][1] == pytest.approx(0.20)
    assert extend_markets(markets, f, NOW, TZ, 0).used == []


def test_before_tomorrow_is_known_the_forecast_replaces_todays_pattern() -> None:
    today_end = datetime(2026, 11, 28, 23, 0, tzinfo=UTC)
    morning = datetime(2026, 11, 28, 9, 0, tzinfo=UTC)
    markets = _markets(morning, today_end, pattern_until=KNOWN_END)
    f = parse_forecast("0.36", _attrs(today_end, 96))
    ext = extend_markets(markets, f, morning, TZ, 1)
    assert ext.reason is None
    assert all(m[1] != 0.18 for m in ext.markets if m[2])  # no pattern left
    assert len(ext.markets) == len([m for m in markets if not m[2]]) + 96


def test_nord_pool_wins_a_gap_stops_and_old_forecasts_are_ignored() -> None:
    markets = _markets(NOW, KNOWN_END)
    overlap = parse_forecast("0.36", _attrs(KNOWN_END - 4 * Q, 100))
    ext = extend_markets(markets, overlap, NOW, TZ, 1)
    starts = [m[0] for m in ext.markets]
    assert len(starts) == len(set(starts))  # no double slots
    assert all(not m[2] for m in ext.markets if m[0] < KNOWN_END)  # Nord Pool kept
    gap = parse_forecast("0.36", _attrs(KNOWN_END + Q, 96))
    assert extend_markets(markets, gap, NOW, TZ, 1).reason == "gap"
    old = parse_forecast("0.36", _attrs(KNOWN_END, 96, made="2026-11-26T04:00:00+01:00"))
    assert stale(old, NOW) and extend_markets(markets, old, NOW, TZ, 1).reason == "stale"
    assert extend_markets([], overlap, NOW, TZ, 1).reason == "no_known_prices"


def test_days_of_92_and_100_quarters() -> None:
    # 29-03-2026 (spring, 23 h) and 25-10-2026 (autumn, 25 h): up to local midnight.
    spring_known_end = datetime(2026, 3, 28, 23, 0, tzinfo=UTC)
    f = parse_forecast("0.36", _attrs(spring_known_end, 120, made="2026-03-28T04:00:00+01:00"))
    ext = extend_markets(_markets(spring_known_end - 8 * Q, spring_known_end), f, spring_known_end - 8 * Q, TZ, 1)
    assert len(ext.used) == 92
    autumn_known_end = datetime(2026, 10, 24, 22, 0, tzinfo=UTC)
    f = parse_forecast("0.36", _attrs(autumn_known_end, 120, made="2026-10-24T04:00:00+02:00"))
    ext = extend_markets(_markets(autumn_known_end - 8 * Q, autumn_known_end), f, autumn_known_end - 8 * Q, TZ, 1)
    assert len(ext.used) == 100


def test_expensive_monday_morning_charges_sunday_night_only_when_taken_into_account() -> None:
    # Known prices to Sunday 24:00 (flat 0.20); forecast Monday 07–09 at 0.60 (low 0.55). Taking it
    # into account the planner charges Sunday night; with low just under the break-even it does not.
    from zephyr_core.forecast_plan import BatteryInput, build_horizon, make_plan
    from zephyr_core.planner import Action, PlannerSettings

    sunday = datetime(2026, 11, 29, 22, 0, tzinfo=TZ)
    known_end = datetime(2026, 11, 30, 0, 0, tzinfo=TZ).astimezone(UTC)
    markets = _markets(sunday.astimezone(UTC), known_end)

    def forecast(peak_low: float) -> list[dict]:
        rows = []
        t = known_end
        for _ in range(96):
            hour = t.astimezone(TZ).hour
            market = 0.60 if 7 <= hour < 9 else 0.20
            low = peak_low if 7 <= hour < 9 else 0.20
            rows.append(
                {"start": t.isoformat(), "end": (t + Q).isoformat(), "market": market, "low": low, "high": market + 0.1, "forecast": True}
            )
            t += Q
        return rows

    battery = BatteryInput(capacity_kwh=11.04, soc=10.0, min_soc=10.0, max_soc=95.0, charge_kw=2.4, deliver_kw=2.4)

    def first_action(peak_low: float) -> Action:
        f = parse_forecast("0.3", {"prices": forecast(peak_low), "forecast_made": "2026-11-29T05:00:00+01:00"})
        ext = extend_markets(markets, f, sunday.astimezone(UTC), TZ, 1)
        slots = build_horizon(
            ext.markets,
            sunday.astimezone(UTC),
            buy=lambda t, m: (m + 0.09) * 1.21,
            sell=lambda t, m, day: m,
            load=lambda t, ahead: 0.2,
            solar=lambda t: 0.0,
            daylight=lambda t: False,
        )
        return make_plan(slots, battery, sunday.astimezone(UTC), PlannerSettings(wear_cost=0.03)).action

    assert first_action(0.55) is Action.CHARGE
    assert first_action(0.22) is not Action.CHARGE


def _real_shape(first: datetime, quarters: int, reversed_band: int | None = None) -> dict:
    """As ha-jeroen-nl builds a row (sensor.py ``_row``): ``market`` bare, ``price``, ``low`` and
    ``high`` all-in with its own tariff, (market + markup + tax) × (1 + VAT). Made-up values."""

    def all_in(market: float) -> float:
        return round((market + 0.02 + 0.1108) * 1.21, 5)

    rows = []
    t = first - 4 * Q
    for i in range(4):
        m = 0.15 + 0.01 * i
        rows.append({"start": t.isoformat(), "end": (t + Q).isoformat(), "price": all_in(m), "market": m})
        t += Q
    for i in range(quarters):
        m = 0.20 + 0.005 * i
        low, high = m - 0.02, m + 0.06
        if i == reversed_band:
            low, high = m + 0.03, m + 0.05  # a band that does not hold the expected price
        row = {"start": t.isoformat(), "end": (t + Q).isoformat(), "price": all_in(m), "market": m, "forecast": True}
        row.update({"low": all_in(low), "high": all_in(high)})
        rows.append(row)
        t += Q
    return {"prices": rows, "forecast_made": "2026-11-28T04:00:00+01:00", "unit_of_measurement": "€/kWh"}


def test_all_in_band_is_turned_back_into_bare_prices() -> None:
    # Seen 28-11 (meerekenen): expected € 0.47, band € 0.66–0.82: the band came all-in.
    f = parse_forecast("0.40", _real_shape(KNOWN_END, 8))
    assert f.band_all_in == 8 and not f.issues
    for i, slot in enumerate(f.slots):
        m = 0.20 + 0.005 * i
        assert slot.band and slot.low <= slot.market <= slot.high
        assert slot.low == pytest.approx(m - 0.02, abs=1e-4) and slot.high == pytest.approx(m + 0.06, abs=1e-4)


def test_band_that_does_not_hold_the_market_price_is_dropped() -> None:
    f = parse_forecast("0.40", _real_shape(KNOWN_END, 8, reversed_band=3))
    slot = f.slots[3]
    assert not slot.band and slot.low == slot.market == slot.high
    assert any("does not hold the market price" in issue for issue in f.issues)
    assert all(s.band for i, s in enumerate(f.slots) if i != 3)


def test_bare_band_stays_as_it_is() -> None:
    f = parse_forecast("0.36", _attrs(KNOWN_END, 4))
    assert f.band_all_in == 0 and f.slots[0].low == pytest.approx(0.17)


def test_dyntarnl_answer_gives_the_forecast_quarters_bare() -> None:
    """DynTarNL's ``dyntarnl.get_prices`` (answer of 4-12, trimmed): only ``forecast`` records,
    ``price_raw`` as the market price; the spread of two forecasters as the band, none with one."""
    import json
    from pathlib import Path

    from zephyr_core.price_forecast import parse_dyntarnl

    path = Path(__file__).resolve().parents[1] / "fixtures" / "prices" / "dyntarnl_get_prices.json"
    forecast = parse_dyntarnl(json.loads(path.read_text()))
    assert len(forecast.slots) == 96 + 8  # the published quarters are left out
    first = forecast.slots[0]
    assert first.start == datetime(2026, 12, 4, 23, 0, tzinfo=UTC)  # 5-12 00:00 local
    assert first.market == pytest.approx(0.277156) and first.band
    assert first.low == pytest.approx(0.258611) and first.high == pytest.approx(0.295701)
    one_source = forecast.slots[-1]  # 6-12: only one forecaster, no band
    assert not one_source.band and one_source.low == one_source.market == one_source.high
    assert forecast.made == datetime(2026, 12, 3, 23, 31, 54, 336960, tzinfo=UTC)
    assert parse_dyntarnl(None).readable is False and parse_dyntarnl({"x": 1}).issues == ["no_records"]


# --- §2.5: align with the last known prices (OPDRACHT-prijsverwachting-dyntarnl-rangorde) ----------


def _slots(first, quarters, market):  # type: ignore[no-untyped-def]
    from zephyr_core.price_forecast import ForecastSlot

    return [
        ForecastSlot(first + QUARTER * i, first + QUARTER * (i + 1), market(i), market(i) - 0.02, market(i) + 0.03, True)
        for i in range(quarters)
    ]


def test_anchor_on_the_overlap_fades_over_24_hours() -> None:
    from zephyr_core.price_forecast import Forecast, anchor, anchored

    tz = ZoneInfo("Europe/Amsterdam")
    start = datetime(2026, 12, 6, 0, 0, tzinfo=UTC)
    slots = _slots(start, 4 * 48, lambda i: 0.40 + 0.001 * (i % 96))
    known = {start + QUARTER * i: 0.40 + 0.001 * (i % 96) - 0.20 for i in range(24)}  # 6 h, 0.20 lower
    a = anchor(known, slots, tz)
    assert a.basis == "overlap" and a.quarters == 24 and a.d == pytest.approx(-0.20)
    first_unknown = start + QUARTER * 24
    out = anchored(Forecast(slots=slots), a.d, first_unknown)
    by = {s.start: s for s in out.slots}
    orig = {s.start: s for s in slots}
    assert by[first_unknown].market - orig[first_unknown].market == pytest.approx(-0.20)
    assert by[first_unknown + timedelta(hours=12)].market - orig[first_unknown + timedelta(hours=12)].market == pytest.approx(-0.10)
    assert by[first_unknown + timedelta(hours=24)].market == pytest.approx(orig[first_unknown + timedelta(hours=24)].market)
    s = by[first_unknown]
    assert s.high - s.low == pytest.approx(0.05)  # the band moves along, its width stays


def test_anchor_by_the_hour_profile_or_none_and_capped() -> None:
    from zephyr_core.price_forecast import anchor

    tz = ZoneInfo("Europe/Amsterdam")
    known_start = datetime(2026, 12, 6, 17, 0, tzinfo=UTC)
    known = {known_start + QUARTER * i: 0.30 for i in range(24)}
    # A run that starts at midnight: the same hours of the day come a day later.
    later = _slots(datetime(2026, 12, 6, 23, 0, tzinfo=UTC), 96, lambda i: 0.45)
    a = anchor(known, later, tz)
    assert a.basis == "hour_profile" and a.d == pytest.approx(-0.15)
    short = _slots(datetime(2026, 12, 6, 23, 0, tzinfo=UTC), 4, lambda i: 0.45)
    none = anchor(known, short, tz)
    assert none.basis == "none" and none.d == 0.0
    far = anchor(known, _slots(known_start, 24, lambda i: 0.75), tz)
    assert far.d == pytest.approx(-0.30)  # |−0.45| capped


def test_epex_predictor_answer() -> None:
    """EpexPredictor ``/prices``: quarters from ``knownUntil`` on are the forecast, without a band."""
    from datetime import UTC, datetime

    from zephyr_core.price_forecast import parse_epex

    fetched = datetime(2026, 12, 7, 14, 0, tzinfo=UTC)
    answer = {
        "prices": [
            {"startsAt": "2026-12-07T22:45:00Z", "total": 0.081},
            {"startsAt": "2026-12-07T23:00:00Z", "total": 0.092},
            {"startsAt": "2026-12-07T23:15:00Z", "total": "x"},
            {"startsAt": "2026-12-07T23:30:00Z", "total": 0.07},
        ],
        "knownUntil": "2026-12-07T23:00:00Z",
    }
    out = parse_epex(answer, fetched)
    assert out.readable and out.made == fetched
    assert [(s.start.isoformat(), s.market, s.low, s.high, s.band) for s in out.slots] == [
        ("2026-12-07T23:00:00+00:00", 0.092, 0.092, 0.092, False),
        ("2026-12-07T23:30:00+00:00", 0.07, 0.07, 0.07, False),
    ]
    assert [(t.isoformat(), v) for t, v in out.published] == [("2026-12-07T22:45:00+00:00", 0.081)]
    assert not parse_epex({"detail": []}, fetched).readable
    assert len(parse_epex({"prices": answer["prices"]}, fetched).slots) == 3  # no knownUntil: all forecast
