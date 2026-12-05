"""OPDRACHT-meting-klein-vermogen: preflight, abort, proposal and the passive count."""

from __future__ import annotations

from zephyr_core.small_power import STEPS, PassiveBands, SetCheck, abort_reason, preflight, proposal

GOOD = SetCheck(online=True, fault=False, soc=55.0, solar_w=0.0, flash_1h=1, foreign_age_s=None)


def _codes(**kw) -> list[str]:  # type: ignore[no-untyped-def]
    args = {"shadow": True, "sets": [GOOD], "house_w": 400.0, "p1_ok": True, "busy": False} | kw
    return [r["code"] for r in preflight(**args)]


def test_preflight_each_condition() -> None:
    assert _codes() == []
    assert _codes(shadow=False) == ["live"]
    assert _codes(sets=[SetCheck(True, True, 55.0, 0.0, 1, None)]) == ["fault"]
    refused = preflight(shadow=True, sets=[SetCheck(True, False, 85.0, 0.0, 1, None)], house_w=400.0, p1_ok=True, busy=False)
    assert refused == [{"code": "soc", "soc": 85}]
    assert _codes(sets=[SetCheck(True, False, 55.0, 40.0, 1, None)]) == ["solar"]
    assert _codes(house_w=120.0) == ["low_load"]
    assert _codes(p1_ok=False) == ["p1"]
    assert _codes(sets=[SetCheck(True, False, 55.0, 0.0, 1, 120.0)]) == ["foreign"]
    assert _codes(sets=[SetCheck(True, False, 55.0, 0.0, 1, 400.0)]) == []  # longer than 5 min ago
    assert _codes(busy=True) == ["busy"]
    assert _codes(sets=[SetCheck(True, False, 55.0, 0.0, 8, None)]) == ["flash"]
    assert _codes(sets=[SetCheck(False, False, None, 0.0, 0, None)]) == ["no_sets"]


def test_abort_reasons() -> None:
    ok = {"foreign": False, "p1_ok": True, "soc": [50.0], "fault": False, "online": True, "house_w": [400.0, 450.0]}
    assert abort_reason(**ok) is None
    assert abort_reason(**ok | {"foreign": True}) == "foreign"
    assert abort_reason(**ok | {"p1_ok": False}) == "p1"
    assert abort_reason(**ok | {"soc": [24.0]}) == "soc"
    assert abort_reason(**ok | {"house_w": [400.0, 700.0, 710.0]}) == "load_jump"  # a jump of 300 W, twice
    # F.1: one odd reading is no jump (a slow meter still showing the step before).
    assert abort_reason(**ok | {"house_w": [400.0, 700.0]}) is None
    assert abort_reason(**ok | {"house_w": [400.0, 700.0, 420.0]}) is None
    assert abort_reason(**ok | {"fault": True}) == "fault"


def _step(power: int, reached: float, stdev: float = 2.0, eff: float | None = 0.9) -> dict:  # type: ignore[type-arg]
    return {"power": power, "samples": 20, "deviation_w": reached - abs(power), "stdev_w": stdev, "efficiency": eff}


def test_proposal() -> None:
    every = [_step(p, abs(p)) for p, _ in STEPS]
    assert proposal(every) == {"deliver": 30, "charge": 50}
    # Below 30 W delivering fine, charging below 65 W nothing: deliver from 30, charge from 100.
    poor = [_step(p, abs(p)) if p < 0 or p >= 65 else _step(p, 0.0) for p, _ in STEPS]
    assert proposal(poor) == {"deliver": 30, "charge": 100}
    # Unstable or inefficient low steps do not count.
    shaky = [_step(p, abs(p), stdev=15.0) if abs(p) < 100 else _step(p, abs(p)) for p, _ in STEPS]
    assert proposal(shaky) == {"deliver": 100, "charge": 100}
    assert proposal([_step(-30, 30.0, eff=0.6)]) == {"deliver": None, "charge": None}


def test_passive_band_counts_a_stable_limit_once() -> None:
    bands = PassiveBands()
    for t in range(0, 180, 2):  # 33 W charging asked for 3 minutes, 0 W reached
        bands.update(float(t), "2026-12-04", 1, 33, 0, 0.0, None)
    view = bands.view()
    assert view["charge 30-60"] == {
        "count": 1,
        "within_share": 0.0,
        "median_ratio": 0.0,
        "efficiency_indicative": None,
        "last": "2026-12-04",
    }
    # A limit that changes within 20 s does not count.
    for t in range(200, 214, 2):
        bands.update(float(t), "2026-12-04", 2, 0, 40, 40.0, None)
    bands.update(214.0, "2026-12-04", 2, 0, 80, 80.0, None)
    assert "deliver 30-60" not in bands.view()
    for t in range(216, 260, 2):
        bands.update(float(t), "2026-12-04", 2, 0, 80, 78.0, 85.0)
    d = bands.view()["deliver 60-100"]
    assert d["count"] == 1 and d["within_share"] == 1.0 and d["efficiency_indicative"] == round(78 / 85, 3)
    again = PassiveBands()
    again.restore(bands.as_dict())
    assert again.view() == bands.view()
    again.prune("2026-12-05")
    assert again.view() == {}


def test_an_aborted_run_proposes_nothing_and_says_how_far_it_got() -> None:
    """F.2: aborted after −150 and −100 W: no proposal; delivered down to 100 W, lower not tested."""
    from zephyr_core.small_power import partial

    steps = [_step(-150, 149.4), _step(-100, 99.5)]
    got = partial(steps)
    assert got["deliver"] == {"ok_down_to": 100, "lower_tested": False}
    assert got["charge"] == {"ok_down_to": None, "lower_tested": False}
    every = [_step(p, abs(p)) for p, _ in STEPS]
    assert partial(every)["deliver"] == {"ok_down_to": 30, "lower_tested": True}


def test_foreign_detail_of_the_latest_change() -> None:
    """OPDRACHT-klein-vermogen-vreemde-sturing: two changes → count 2, the details of the last."""
    from zephyr_core.small_power import FOREIGN_S, ForeignChange, foreign_detail

    changes = [
        ForeignChange(at=1000.0, set="Set 1", limit="input", from_w=0, to_w=400),
        ForeignChange(at=1100.0, set="Set 1", limit="output", from_w=800, to_w=0),
    ]
    detail = foreign_detail(changes, 1220.0)
    assert detail == {
        "set": "Set 1",
        "age_s": 120,
        "wait_s": round(FOREIGN_S - 120),
        "limit": "output",
        "from_w": 800,
        "to_w": 0,
        "count_15m": 2,
    }
    assert foreign_detail(changes, 1100.0 + 2000)["count_15m"] == 0
    assert foreign_detail(changes, 1100.0 + 2000)["wait_s"] == 0
    assert foreign_detail([], 0.0) == {}
