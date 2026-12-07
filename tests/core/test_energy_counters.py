"""Own energy counters per set (SPEC-tellers T1)."""

from __future__ import annotations

import dataclasses

import pytest

from conftest import load_fixture
from zephyr_core.energy_counters import HOLD, EnergyCounters, pack_energy
from zephyr_core.models import SetReport
from zephyr_core.zensdk import parse_report


def _report(name: str = "charge_2400", **kw: object) -> SetReport:
    return dataclasses.replace(parse_report(load_fixture(name)), **kw)  # type: ignore[arg-type]


def _charging(watts: float = 2400.0) -> SetReport:
    return _report(charge_power_ac=watts, deliver_power_ac=0.0, solar_power=0.0, solar_power_inputs=())


def _run(c: EnergyCounters, serial: str, report: SetReport, start: float, end: float) -> None:
    """Good reports every 5 s from ``start`` to ``end`` (both included)."""
    t = start
    while t <= end:
        c.observe(serial, report, t, good=True)
        t += 5.0


def test_constant_power_for_a_quarter() -> None:
    c = EnergyCounters()
    for t in range(0, 901, 5):
        c.observe("A", _charging(), float(t), good=True)
    assert c.sets["A"].kwh["charged"] == pytest.approx(0.600)
    assert c.totals["charged"] == pytest.approx(0.600)
    assert c.sets["A"].kwh["discharged"] == 0.0


def test_failed_reads_within_hold_keep_counting() -> None:
    c = EnergyCounters()
    c.observe("A", _charging(), 0.0, good=True)
    for t in (5.0, 10.0, 15.0, 20.0, 25.0, 30.0):
        c.observe("A", None, t, good=False)
    _run(c, "A", _charging(), 35.0, 900.0)
    assert c.sets["A"].kwh["charged"] == pytest.approx(0.600)
    assert c.sets["A"].gap is None and c.sets["A"].gaps == []


def test_beyond_hold_a_gap_starts() -> None:
    c = EnergyCounters()
    c.observe("A", _charging(), 0.0, good=True)
    c.observe("A", None, 100.0, good=False)
    assert c.sets["A"].gap is not None
    assert c.sets["A"].kwh["charged"] == pytest.approx(2.4 * HOLD / 3600)  # held, then nothing
    c.observe("A", None, 200.0, good=False)
    gap = c.observe("A", _charging(), 300.0, good=True)
    assert gap is not None and gap["seconds"] == 300 - HOLD
    assert gap["start"] == "1970-01-01T00:01:00+00:00" and gap["end"] == "1970-01-01T00:05:00+00:00"


def test_long_pause_between_good_reports_is_a_gap() -> None:
    c = EnergyCounters()
    c.observe("A", _charging(), 0.0, good=True)
    c.observe("A", _charging(), 600.0, good=True)  # HA hung for 10 minutes: interpolated
    assert c.sets["A"].kwh["charged"] == pytest.approx(2.4 * 600 / 3600)
    assert len(c.sets["A"].gaps) == 1 and c.sets["A"].gaps[0]["method"] == "interpolate"


def test_set_pv_counts_as_solar_not_battery() -> None:
    c = EnergyCounters()
    pv = _report("standby", solar_power=500.0, solar_power_inputs=(250.0, 250.0), charge_power_ac=0.0, deliver_power_ac=0.0)
    _run(c, "A", pv, 0.0, 3600.0)
    counter = c.sets["A"]
    assert counter.kwh["solar"] == pytest.approx(0.5) and counter.kwh["charged"] == 0.0 and counter.kwh["discharged"] == 0.0
    assert counter.has_solar


def test_counters_never_drop_and_totals_add_increases() -> None:
    c = EnergyCounters()
    _run(c, "A", _charging(), 0.0, 900.0)
    _run(c, "B", _charging(1200.0), 0.0, 1800.0)
    assert c.totals["charged"] == pytest.approx(0.6 + 0.6)
    # Set B is replaced by a new serial: the total keeps its value and goes on.
    del c.sets["B"]
    _run(c, "C", _charging(1200.0), 1800.0, 3600.0)
    assert c.totals["charged"] == pytest.approx(1.2 + 0.6)


def test_restore_keeps_states_and_holds_nothing() -> None:
    c = EnergyCounters()
    _run(c, "A", _charging(), 0.0, 1800.0)
    stored = c.as_dict()
    again = EnergyCounters()
    again.restore(stored)
    assert again.sets["A"].kwh["charged"] == pytest.approx(1.2) and again.totals["charged"] == pytest.approx(1.2)
    again.observe("A", _charging(), 1810.0, good=True)  # a quick restart: just counts on
    assert again.sets["A"].kwh["charged"] == pytest.approx(1.2 + 2.4 * 10 / 3600)
    assert again.sets["A"].gaps == []


def test_pack_energy() -> None:
    report = _report("standby")
    capacities = {p.serial: 2.88 for p in report.packs}
    expected = sum(2.88 * p.soc / 100 for p in report.packs)
    assert pack_energy(report, capacities) == pytest.approx(expected)
    assert pack_energy(report, {}) is None


# --- T2: filling gaps ------------------------------------------------------------------

CAPACITY = {"JO2A": 2.40, "GO2A": 2.88}


def _caps(report: SetReport) -> dict[str, float]:
    return {p.serial: CAPACITY[p.serial[:4]] for p in report.packs}


def _with_soc(report: SetReport, soc: float) -> SetReport:
    return dataclasses.replace(report, packs=tuple(dataclasses.replace(p, soc=soc) for p in report.packs))


def _energy(report: SetReport) -> float:
    return sum(_caps(report)[p.serial] * p.soc / 100 for p in report.packs)


def test_short_gap_at_the_same_power_is_interpolated() -> None:
    c = EnergyCounters()
    before = _with_soc(_charging(), 50.0)
    _run_caps(c, before, 0.0, 60.0)
    c.observe("A", None, 70.0, good=False)
    # 5 min later: 2.4 kW all the time → ≈ 0.2 kWh in, ≈ 0.18 kWh in the packs (2 % of 11.04 kWh ≈ 0.22).
    after = _with_soc(_charging(), 52.0)
    gap = c.observe("A", after, 360.0, good=True, capacities=_caps(after), daylight=lambda a, b: False)
    assert gap is not None and gap["method"] == "interpolate"
    assert c.sets["A"].kwh["charged"] == pytest.approx(2.4 * 360 / 3600)
    assert c.sets["A"].estimated["charged"] == pytest.approx(2.4 * (360 - 120) / 3600)
    assert c.sets["A"].kwh["solar"] == 0.0


def _run_caps(c: EnergyCounters, report: SetReport, start: float, end: float) -> None:
    t = start
    while t <= end:
        c.observe("A", report, t, good=True, capacities=_caps(report))
        t += 5.0


def test_different_power_fills_from_the_soc() -> None:
    c = EnergyCounters()
    before = _with_soc(_charging(2400.0), 50.0)
    _run_caps(c, before, 0.0, 0.0)
    after = _with_soc(_charging(600.0), 55.0)  # +5 % of 11.04 kWh
    gap = c.observe("A", after, 300.0, good=True, capacities=_caps(after))
    assert gap is not None and gap["method"] == "soc"
    delta = _energy(after) - _energy(before)
    assert delta == pytest.approx(0.552)
    # In total the packs' gain divided by the efficiency (the held minute included).
    assert c.sets["A"].kwh["charged"] == pytest.approx(delta / 0.92)


def test_soc_drop_fills_delivered() -> None:
    c = EnergyCounters()
    deliver = _report("deliver_760")
    before = _with_soc(deliver, 60.0)
    c.observe("A", before, 0.0, good=True, capacities=_caps(before))
    after = _with_soc(dataclasses.replace(deliver, deliver_power_ac=200.0), 56.0)
    gap = c.observe("A", after, 3600.0, good=True, capacities=_caps(after))
    assert gap is not None and gap["method"] == "soc"
    delta = _energy(before) - _energy(after)
    assert c.sets["A"].kwh["discharged"] == pytest.approx(delta * 0.88)
    assert c.sets["A"].kwh["charged"] == 0.0


def test_interpolation_that_disagrees_with_the_packs_falls_back_to_the_soc() -> None:
    c = EnergyCounters()
    before = _with_soc(_charging(), 50.0)
    c.observe("A", before, 0.0, good=True, capacities=_caps(before))
    after = _with_soc(_charging(), 50.0)  # power said 2.4 kW, but the packs did not fill
    gap = c.observe("A", after, 600.0, good=True, capacities=_caps(after))
    assert gap is not None and gap["method"] == "soc" and gap["kwh"] == {}


def test_long_gap_is_never_interpolated() -> None:
    c = EnergyCounters()
    before = _with_soc(_charging(), 20.0)
    c.observe("A", before, 0.0, good=True, capacities=_caps(before))
    after = _with_soc(_charging(), 40.0)
    gap = c.observe("A", after, 3600.0, good=True, capacities=_caps(after))
    assert gap is not None and gap["method"] == "soc"


def test_set_pv_in_a_gap_by_day_and_by_night() -> None:
    pv = _with_soc(_report("standby", solar_power=400.0, solar_power_inputs=(200.0, 200.0), charge_power_ac=0.0), 50.0)
    for light, expected in ((True, 0.4 * (3600 - HOLD) / 3600), (False, 0.0)):
        c = EnergyCounters()
        c.observe("A", pv, 0.0, good=True, capacities=_caps(pv))
        after = _with_soc(pv, 50.0)
        c.observe("A", after, 3600.0, good=True, capacities=_caps(after), daylight=lambda a, b, light=light: light)
        assert c.sets["A"].kwh["solar"] == pytest.approx(0.4 * HOLD / 3600 + expected)


def test_restart_fills_the_downtime() -> None:
    c = EnergyCounters()
    before = _with_soc(_charging(), 30.0)
    _run_caps(c, before, 0.0, 600.0)
    again = EnergyCounters()
    again.restore(c.as_dict())
    after = _with_soc(_charging(600.0), 40.0)
    gap = again.observe("A", after, 600.0 + 3600.0, good=True, capacities=_caps(after))
    assert gap is not None and gap["restart"] and gap["method"] == "soc"
    assert again.sets["A"].estimated["charged"] == pytest.approx((_energy(after) - _energy(before)) / 0.92)  # no hold after a restart
    assert again.totals["charged"] == pytest.approx(again.sets["A"].kwh["charged"])


def test_unknown_pack_capacity_leaves_a_long_gap_empty() -> None:
    c = EnergyCounters()
    c.observe("A", _charging(), 0.0, good=True)
    gap = c.observe("A", _charging(600.0), 3600.0, good=True)
    assert gap is not None and gap["method"] == "none" and gap["kwh"] == {}


# --- T4 (SPEC-tellers §8): efficiency per power band and day balance ------------------------------


def _ac_dc(ac: float, dc: float, charging: bool = True) -> SetReport:
    if charging:
        return _report(charge_power_ac=ac, deliver_power_ac=0.0, battery_power_dc=dc, solar_power=0.0, solar_power_inputs=())
    return _report(charge_power_ac=0.0, deliver_power_ac=ac, battery_power_dc=-dc, solar_power=0.0, solar_power_inputs=())


def test_efficiency_is_learned_per_band() -> None:
    c = EnergyCounters()
    _run(c, "A", _ac_dc(1000.0, 940.0), 0.0, 3600.0)  # mid band, 1 kWh: η_in 0.94
    _run(c, "A", _ac_dc(300.0, 240.0, charging=False), 3700.0, 3700.0 + 6 * 3600)  # low band out: 1.8 kWh, η_out 1.25 → too high
    counter = c.sets["A"]
    assert counter.eta("in", "mid") == pytest.approx(0.94, abs=0.001)
    assert counter.eta("in", "high") is None  # nothing measured there
    assert counter.eta("out") is None  # outside the plausible range
    _run(c, "A", _ac_dc(2000.0, 2300.0, charging=False), 30000.0, 33600.0)  # high band out: η_out 0.87
    assert counter.eta("out", "high") == pytest.approx(2000 / 2300, abs=0.001)
    view = c.diagnostics()["sets"][0]["efficiency"]
    assert view["in"]["mid"] == pytest.approx(0.94, abs=0.001) and view["kwh"]["mid"][0] == pytest.approx(
        1.0, abs=0.02
    )  # + the hold after the last report


def test_solar_time_is_not_learned() -> None:
    c = EnergyCounters()
    report = dataclasses.replace(_ac_dc(1000.0, 940.0), solar_power=300.0)
    _run(c, "A", report, 0.0, 7200.0)
    assert c.sets["A"].bands == {}


def test_day_balance_against_the_packs() -> None:
    c = EnergyCounters()
    c.day_of = lambda epoch: "d1" if epoch < 86400 else "d2"
    start = _with_soc(_ac_dc(1000.0, 920.0), 40.0)
    t = 82800.0
    while t < 86400.0:
        c.observe("A", start, t, good=True, capacities=_caps(start))
        t += 5.0
    # 1 kWh AC in at η 0.92 → 0.92 kWh in the packs; the packs show that at the first report of d2.
    gained = 0.92 / sum(_caps(start).values()) * 100
    end = _with_soc(_ac_dc(0.0, 0.0), 40.0 + gained)
    c.observe("A", end, 86400.0, good=True, capacities=_caps(end))
    balance = c.sets["A"].balances[-1]
    assert balance["day"] == "d1" and balance["charged_kwh"] == pytest.approx(1.0, abs=0.01)
    assert balance["learned"] == {"in": True, "out": False} and balance["eta_in"] == pytest.approx(0.92, abs=0.001)
    assert abs(balance["diff_pct"]) < 2.0
    kept = EnergyCounters()
    kept.restore(c.as_dict())
    assert kept.sets["A"].balances[-1]["day"] == "d1" and kept.sets["A"].eta("in") == pytest.approx(0.92, abs=0.001)


def test_band_etas_over_all_sets() -> None:
    from zephyr_core.energy_counters import SetCounter, band_etas

    a, b = SetCounter("A"), SetCounter("B")
    a.bands = {"2026-12-01": {"low": [0.0, 0.0, 0.3, 0.4]}}  # AC out 0.3, DC out 0.4
    b.bands = {"2026-12-02": {"low": [0.0, 0.0, 0.5, 0.6], "mid": [0.0, 0.0, 0.2, 0.22]}}
    out = band_etas([a, b], "out")
    assert out == ((0.0, 500.0, round(0.8 / 1.0, 4)),)  # mid has too little energy
    assert band_etas([a, b], "in") == ()


def test_an_efficiency_above_1_is_not_used() -> None:
    """MEET-report 7-12: delivering, the packs add up to less than the AC power (799 W against
    790 W), so AC/DC learned ±1.01. That is no efficiency: not used (the default instead)."""
    from zephyr_core.energy_counters import SetCounter

    counter = SetCounter(serial="x")
    counter.bands["2026-12-07"] = {"mid": [0.0, 0.0, 7.99, 7.90]}
    assert counter.eta("out") is None
    counter.bands["2026-12-07"] = {"mid": [0.0, 0.0, 7.60, 7.90]}
    assert counter.eta("out") == pytest.approx(7.60 / 7.90)
