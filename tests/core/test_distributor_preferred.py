"""A preferred set works first, in both directions (OPDRACHT-verdeler-voorkeursset)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from test_distributor import Model

from zephyr_core.distributor import Distributor, DistSet

MIN_SOC, MAX_SOC = 10.0, 100.0


@dataclass
class Set(Model):
    """A set with its own charge and deliver maximum, and its room to the SOC limits."""

    charge_w: float = 1600.0
    deliver_w: float = 800.0

    def view(self, min_soc: float = MIN_SOC, max_soc: float = MAX_SOC) -> DistSet:
        return DistSet(
            key=self.key,
            number=self.number,
            soc=self.soc,
            capacity_kwh=self.capacity_kwh,
            max_charge=0.0 if self.soc >= max_soc - 0.5 else self.charge_w,
            max_deliver=0.0 if self.soc <= min_soc + 0.5 else self.deliver_w,
            power=self.power,
            room_charge_kwh=max(0.0, max_soc - self.soc) / 100 * self.capacity_kwh,
            room_deliver_kwh=max(0.0, self.soc - min_soc) / 100 * self.capacity_kwh,
        )


def _sets(soc_1600: float, soc_800: float) -> list[Set]:
    """The user's setup: a 1600 AC+ (2 × AB2000L) and an 800 Plus (1 × AB2000L)."""
    return [
        Set("big", 1, soc_1600, capacity_kwh=3.84, charge_w=1600, deliver_w=800, start_s=5),
        Set("small", 2, soc_800, capacity_kwh=1.92, charge_w=1000, deliver_w=800, start_s=5),
    ]


def _run(sets: list[Set], demand: Callable[[float], int], seconds: int, dist: Distributor, start: float = 0.0) -> list[dict[str, int]]:
    out = []
    for t in range(seconds):
        now = start + float(t)
        result = dist.step(now, demand(now), [m.view() for m in sets])
        for m in sets:
            m.run(now, result.setpoints[m.key], 1.0)
        out.append(result.setpoints)
    return out


def _dist(preferred: int | None = 1) -> Distributor:
    d = Distributor()
    d.preferred = preferred
    d.min_share = (50.0, 50.0)
    return d


def test_at_night_the_preferred_set_delivers_alone_until_its_minimum() -> None:
    """1600 at 46 %, 800 Plus at 80 %: without a preference the fuller 800 Plus would deliver."""
    sets = _sets(46, 80)
    dist = _dist()
    out = _run(sets, lambda t: -350, 4 * 3600, dist)
    assert all(o["small"] == 0 for o in out[: 3 * 3600])  # the 1600 alone, no SOC swap
    assert dist.counts["would_swap"] == 0 and dist.counts["swaps"] == 0
    assert sets[0].soc <= MIN_SOC + 1
    assert out[-1]["small"] == -350 and out[-1]["big"] == 0  # empty: the 800 Plus takes over


def test_without_a_preference_nothing_changes() -> None:
    sets = _sets(46, 80)
    out = _run(sets, lambda t: -350, 600, _dist(None))
    assert out[-1] == {"big": 0, "small": -350}


def test_charging_the_preferred_set_first_also_when_it_is_fuller() -> None:
    sets = _sets(80, 30)
    out = _run(sets, lambda t: 900, 900, _dist())
    assert all(o["small"] == 0 for o in out[60:])
    assert out[-1]["big"] == 900


def test_a_peak_adds_the_other_set_and_fills_the_preferred_one_first() -> None:
    sets = _sets(50, 50)
    dist = _dist()
    out = _run(sets, lambda t: 600 if t < 120 else 2200, 160, dist)
    assert out[119] == {"big": 600, "small": 0}
    peak = out[-1]
    assert peak["big"] == 1600 and peak["small"] == 600
    first = next(i for i, o in enumerate(out) if i >= 120 and o["small"] > 0)
    assert first - 120 <= 4  # §4.4: above 100 % of the active set within 3 s


def test_the_other_set_gets_at_least_its_minimum() -> None:
    """Just above the preferred set's limit the second set still gets a share it can start on."""
    sets = _sets(50, 50)
    dist = _dist()
    out = _run(sets, lambda t: 1620, 60, dist)
    assert out[-1]["small"] >= 50 and out[-1]["big"] + out[-1]["small"] == 1620


def test_back_from_full_only_with_room_again() -> None:
    """Charging: the 1600 is full, the 800 Plus charges. One percent less is no reason to start the
    1600 again; with 5 points and 0.4 kWh of room it takes over (first on, then the other off)."""
    sets = _sets(99.6, 40)
    dist = _dist()
    out = _run(sets, lambda t: 500, 600, dist)
    assert out[-1] == {"big": 0, "small": 500}
    sets[0].soc = 98.0  # own use at full: 0.08 kWh of room
    out = _run(sets, lambda t: 500, 900, dist, start=600)
    assert all(o["big"] == 0 for o in out)
    sets[0].soc = 88.0  # 0.46 kWh of room
    out = _run(sets, lambda t: 500, 900, dist, start=1500)
    assert out[-1] == {"big": 500, "small": 0}
    assert dist.counts["swaps"] == 1


def test_equal_power_goes_before_the_preference() -> None:
    sets = _sets(50, 50)
    dist = _dist()
    dist.equal_power = True
    out = _run(sets, lambda t: 2000, 120, dist)
    assert out[-1] == {"big": 1000, "small": 1000}


def test_the_ranking_in_the_diagnosis() -> None:
    sets = _sets(46, 80)
    dist = _dist()
    _run(sets, lambda t: -350, 5, dist)
    diag = dist.diagnostics(5.0)
    assert diag["preferred"] == 1
    assert diag["rank"] == {"deliver": [1, 2], "charge": [1, 2]}
    assert diag["sets"]["big"]["preferred"] and not diag["sets"]["small"]["preferred"]
