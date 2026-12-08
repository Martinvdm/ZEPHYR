"""Write and relay counters over a restart, per day and per cause (OPDRACHT-tellers-relais-flash)."""

from __future__ import annotations

import copy

from conftest import load_fixture
from zephyr_core.counters import SetCounters
from zephyr_core.engine import Command, SetView, ZephyrEngine, _SetState
from zephyr_core.settings import Settings
from zephyr_core.zensdk import parse_report

WALL = 1_800_000_000.0


def _view(raw: dict | None = None) -> SetView:
    return SetView("a", 1, parse_report(raw or load_fixture("deliver_760")), True)


def test_counters_continue_over_a_restart() -> None:
    before = SetCounters()
    for t in (100.0, 50_000.0, 90_000.0, 90_500.0):
        before.record("power", t, "2026-11-27")
    before.record("standby", 90_600.0, "2026-11-27")
    before.observe_ac_status(1, 90_600.0)
    stored = before.as_dict(now=91_000.0, wall=WALL)  # 100.0 is older than 24 h: dropped

    after = SetCounters()  # new process: the monotonic clock starts again
    after.record("power", 20.0, "2026-11-27")
    after.restore(stored, now=30.0, wall=WALL + 60)
    snap = after.snapshot(30.0)
    assert snap["ram_24h"] == 4 and snap["ram_1h"] == 3  # 90 000, 90 500 and the new one
    assert snap["flash_24h"] == 1 and snap["flash_by_cause"]["standby"] == 1
    assert snap["days"][0]["ram"] == 5 and snap["days"][0]["flash_by_cause"] == {"standby": 1}
    assert snap["flash_by_cause"] == {"standby": 1, "soc_limits": 0, "startup": 0, "grid_reverse": 0, "test": 0, "offgrid": 0}

    # The first report after the restart: same acStatus, no switch; a change counts.
    after.observe_ac_status(1, 31.0)
    assert after.snapshot(31.0)["relay_24h"] == 0
    after.observe_ac_status(0, 32.0, "2026-11-27")
    assert after.snapshot(32.0)["relay_24h"] == 1


def test_an_event_of_25_hours_ago_no_longer_counts() -> None:
    c = SetCounters()
    c.record("power", 0.0)
    assert c.snapshot(3_600.0)["ram_24h"] == 1
    assert c.snapshot(25 * 3_600.0)["ram_24h"] == 0


def test_relay_reported_commanded_and_pack_state_per_day() -> None:
    c = SetCounters()
    c.observe_ac_status(1, 0.0, "d")
    c.observe_pack_state(2, 0.0, "d")
    c.observe_pack_state(1, 10.0, "d")  # the set turns by itself
    c.observe_ac_status(2, 10.0, "d")
    day = c.snapshot(20.0)["days"][0]
    assert (day["relay"], day["relay_commanded"], day["pack_state"]) == (1, 0, 1)
    assert "relay_mismatch" not in day
    for t in (30.0, 40.0, 50.0):
        c.observe_ac_status(1 if t != 40.0 else 2, t, "d")
    assert c.snapshot(60.0)["days"][0]["relay_mismatch"] is True
    for t in range(10):
        c.record("x", float(t), f"2026-11-{t + 10}")
    assert len(c.days) == 7


def test_a_command_with_the_reported_direction_is_no_relay_switch() -> None:
    e = ZephyrEngine()
    e.p1_reported(0, 300)
    e.step(0, [_view()])  # reports acMode 2 (deliver) and delivers 760 W; the first step sends 0 W
    day = e.counters(1)["a"]["days"]
    assert e.counters(1)["a"]["relay_commanded_24h"] == 1  # 0 W stops the delivering set
    assert day == [] or day[0]["relay_by_cause"]["stop"] == 1

    # The set reports charging; a large import turns the direction: one commanded switch.
    e2 = ZephyrEngine()
    charging = SetView("a", 1, parse_report(load_fixture("charge_2400")), True)
    turned = []
    for t in range(0, 60, 2):
        e2.p1_reported(t, 4000)
        turned += [c for c in e2.step(t, [charging]).commands if c.props.get("acMode") == 2]
    assert turned
    counts = e2.counters(61)["a"]
    # The first step sends 0 W (stop), then delivering (start); the set keeps reporting charging,
    # so the command repeats, but a repeat is no new switch.
    assert counts["relay_commanded_24h"] == 2


def test_soc_limits_at_the_first_sight_count_as_startup() -> None:
    e = ZephyrEngine(Settings(min_soc=10, max_soc=95))
    e.p1_reported(0, 0)
    first = e.step(0, [_view()])
    limits = [c for c in first.commands if c.kind == "soc_limits"]
    assert limits and limits[0].kinds == ["startup"]
    assert e.counters(1)["a"]["flash_by_cause"]["startup"] == 1


def test_grid_reverse_riding_along_is_counted_too() -> None:
    command = Command("a", {"outputLimit": 300, "gridReverse": 2}, "power")
    assert command.kinds == ["power", "grid_reverse"]
    assert Command("a", {"gridReverse": 2}, "grid_reverse").kinds == ["grid_reverse"]


def test_live_counting_is_left_to_the_writer() -> None:
    e = ZephyrEngine()
    e.count_commands = False
    e.p1_reported(0, 300)
    r = e.step(0, [_view()])
    assert r.commands and e.counters(1)["a"]["ram_24h"] == 0
    e.counters_record("a", "power", 1)
    assert e.counters(1)["a"]["ram_24h"] == 1


# --- OPDRACHT-zonneladen §3: own starts and stops count as relay switches ------------------


def _report_power(power: int) -> SetView:
    data = copy.deepcopy(load_fixture("charge_2400"))
    props = data["properties"]
    props["gridInputPower"] = max(power, 0)
    props["outputHomePower"] = max(-power, 0)
    props["outputPackPower"] = max(power, 0)
    props["packInputPower"] = max(-power, 0)
    props["electricLevel"] = 60
    for pack in data["packData"]:
        pack["socLevel"] = 60
    return SetView("a", 1, parse_report(data), True)


def _relay_day(e: ZephyrEngine, now: float) -> dict[str, int]:
    days = e.counters(now)["a"]["days"]
    return days[-1]["relay_by_cause"] if days else {}


def test_idle_charge_idle_counts_two_own_switches() -> None:
    e = ZephyrEngine()
    e.day_of = lambda now: "d"  # type: ignore[method-assign]
    state = e._sets.setdefault("a", _SetState())
    idle = _report_power(0)
    e._commands(0, [idle], {"a": 0}, False)
    e._commands(10, [idle], {"a": 100}, False)  # start: inputLimit 0 → 100 W, acMode unchanged
    e._commands(80, [_report_power(100)], {"a": 0}, False)  # stop
    assert state.counters.snapshot(90)["relay_commanded_24h"] == 2
    by_cause = _relay_day(e, 90)
    assert (by_cause["start"], by_cause["stop"], by_cause["direction"], by_cause["standby"]) == (1, 1, 0, 0)


def test_charge_to_deliver_counts_one_and_a_set_stopping_itself_none() -> None:
    e = ZephyrEngine()
    e.day_of = lambda now: "d"  # type: ignore[method-assign]
    state = e._sets.setdefault("a", _SetState())
    e._commands(0, [_report_power(500)], {"a": 500}, False)  # already charging: no switch
    e._commands(10, [_report_power(500)], {"a": -400}, False)  # direction
    assert state.counters.snapshot(20)["relay_commanded_24h"] == 1
    assert _relay_day(e, 20)["direction"] == 1
    # The set gets full and stops by itself: reported +1, commanded +0.
    state.counters.observe_ac_status(1, 30, "d")
    state.counters.observe_ac_status(0, 40, "d")
    day = state.counters.snapshot(50)["days"][-1]
    assert day["relay"] == 1 and day["relay_commanded"] == 1
    assert day["relay_by_cause"]["set"] == 0  # one reported, one own: nothing left for the set


def test_without_ac_status_the_set_switches_come_from_the_pack_state() -> None:
    """OPDRACHT-ui-relais-kolommen: a 2400 AC+ reports no acStatus; packState shows what the set did."""
    c = SetCounters()
    c.observe_pack_state(0, 0.0, "d")
    for t, state in ((10.0, 1), (20.0, 0), (30.0, 2), (40.0, 0)):
        c.observe_pack_state(state, t, "d")
    c.record("relay_commanded:start", 10.0, "d")
    snap = c.snapshot(50.0)
    assert "relay_24h" not in snap
    assert snap["set_source"] == "pack_state" and snap["set_switches_24h"] == 4
    assert snap["relay_commanded_24h"] == 1
    day = snap["days"][0]
    assert "relay" not in day  # never null
    assert day["set_switches"] == 4 and day["relay_by_cause"]["set"] == 3
    assert day["relay_mismatch"] is True
    after = SetCounters()
    after.restore(c.as_dict(50.0, 1_000.0), 50.0, 1_000.0)
    assert after.set_source() == "pack_state"


def test_nothing_reported_gives_no_set_switches() -> None:
    c = SetCounters()
    c.record("relay_commanded:start", 0.0, "d")
    snap = c.snapshot(1.0)
    assert "set_switches_24h" not in snap and "set_source" not in snap
    day = snap["days"][0]
    assert "set_switches" not in day and "relay" not in day and "set" not in day["relay_by_cause"]


def test_packstate_flapping_at_rest_is_no_relay_switch() -> None:
    """OPDRACHT-packstate-flapperen-vol §2: a 2400 AC+ (no acStatus) full and at rest flips
    packState 0 → 2 → 0 every 2 minutes at 0 W: counted as pack_state, not as a set switch.
    A real start of delivering (limit 1000, −1000 W) is one."""
    c = SetCounters()
    c.observe_pack_state(1, 0.0, "d", power=1200, limits=(1200, 0))  # charging
    c.ram.append(5.0)
    c.observe_pack_state(0, 10.0, "d", power=0, limits=(0, 0))  # stopped by ZEPHYR: a switch
    for i in range(10):
        c.observe_pack_state(2 if i % 2 == 0 else 0, 200.0 + 120 * i, "d", power=0, limits=(0, 0), detail={"soc": 95})
    day = c.snapshot(2000.0)["days"][0]
    assert day["pack_state"] == 11 and day["pack_state_idle"] == 10 and day["set_switches"] == 1
    assert c.snapshot(2000.0)["set_switches_24h"] == 1
    c.observe_pack_state(2, 2100.0, "d", power=-1000, limits=(0, 1000))  # a real start of delivering
    assert c.snapshot(2200.0)["days"][0]["set_switches"] == 2
    # The timeline: from/to, at rest or not, an own command shortly before.
    first, flip, start = c.timeline[0], c.timeline[1], c.timeline[-1]
    assert first["commanded"] is True and first["idle"] is False and first["limits_changed"] is True
    assert flip["idle"] is True and flip["commanded"] is False and flip["soc"] == 95 and (flip["from"], flip["to"]) == (0, 2)
    assert start["idle"] is False and start["output_limit"] == 1000
    # Kept over a restart, with wall-clock times.
    stored = c.as_dict(2200.0, 1_000_000.0)
    again = SetCounters()
    again.restore(stored, 50.0, 1_000_100.0)
    assert len(again.timeline) == 12 and again.timeline_view(50.0, 1_000_100.0)[-1]["at"] == stored["timeline"][-1]["at"]
