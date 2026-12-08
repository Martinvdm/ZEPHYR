"""OPDRACHT-groepszekering-per-fase: the default 16 A circuit per phase, not over all sets."""

from __future__ import annotations

import pytest

from zephyr_core.engine import SetView, fuse_groups, within_groups

CAP = 16 * 230.0


def _v(key: str, phase: str | None = None, group: str | None = None) -> SetView:
    return SetView(key=key, number=int(key[-1]), report=None, online=True, phase=phase, fuse_group=group)


def test_sets_on_different_phases_do_not_share_a_circuit() -> None:
    sets = [_v("s1", "L3"), _v("s2", "L1"), _v("s3", "L3")]
    groups = fuse_groups(sets, None, 100)
    assert [(g.name, g.keys) for g in groups] == [("phase:L3", ("s1", "s3"))]  # L1 alone: no limit
    # The report: a Pro and an 800 Plus on L3 (2,400 + 1,000) stay under 16 A, the Pro on L1 apart:
    # together 5,800 W, not 3,680.
    limits = within_groups({"s1": 2400, "s2": 2400, "s3": 1000}, groups)
    assert sum(limits.values()) == pytest.approx(5800)
    # Above 16 A on L3 the sets there share it by their limits.
    limits = within_groups({"s1": 2400, "s2": 2400, "s3": 1600}, groups)
    assert limits["s2"] == 2400
    assert limits["s1"] + limits["s3"] == pytest.approx(CAP) and limits["s1"] / limits["s3"] == pytest.approx(1.5)


def test_two_sets_on_one_phase_share_16_a() -> None:
    groups = fuse_groups([_v("s1", "L3"), _v("s2", "L3")], None, 100)
    assert sum(within_groups({"s1": 2400, "s2": 2400}, groups).values()) == pytest.approx(CAP)


def test_unknown_phases_count_as_one_circuit_as_before() -> None:
    groups = fuse_groups([_v("s1"), _v("s2"), _v("s3", "L2")], None, 100)
    assert [(g.name, g.keys, g.default) for g in groups] == [("phase:?", ("s1", "s2"), True)]


def test_a_filled_in_group_fuse_puts_all_sets_on_one_circuit() -> None:
    groups = fuse_groups([_v("s1", "L1"), _v("s2", "L3")], 25, 100)
    assert [(g.name, g.cap_w) for g in groups] == [("all", 25 * 230.0)]


def test_groups_per_set_each_their_own() -> None:
    sets = [_v("s1", "L1", "A"), _v("s2", "L1", "A"), _v("s3", "L1", "B")]
    groups = fuse_groups(sets, None, 100)
    assert sorted((g.name, g.keys) for g in groups) == [("group:A", ("s1", "s2"))]  # B alone: no default limit
    with_fuse = fuse_groups(sets, 20, 100)
    assert sorted((g.name, g.cap_w) for g in with_fuse) == [("group:A", 20 * 230.0), ("group:B", 20 * 230.0)]
    limits = within_groups({"s1": 2400, "s2": 2400, "s3": 2400}, with_fuse)
    assert limits["s3"] == 2400 and limits["s1"] + limits["s2"] == pytest.approx(4600)
