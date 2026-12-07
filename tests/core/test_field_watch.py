"""Fields of firmware 2.0.5+ without a known meaning, watched per set (BEVINDING-firmware-210)."""

from __future__ import annotations

from zephyr_core.field_watch import KEEP_CHANGES, FieldWatch


def _raw(**props: object) -> dict[str, object]:
    return {"version": 4, "properties": {"derateFlag": 0, "chargeAvailPower": 0, **props}}


def test_changes_with_what_the_set_did_and_the_time_per_value() -> None:
    w = FieldWatch()
    ctx = {"ac_mode": 2, "power": -799}
    w.observe(_raw(), ctx, 0.0, "t0")
    w.observe(_raw(), ctx, 600.0, "t1")
    w.observe(_raw(derateFlag=1), {**ctx, "inv_temp_c": 52.0}, 1800.0, "t2")
    w.observe(_raw(derateFlag=1), ctx, 3600.0, "t3")
    view = w.view()
    assert view["now"] == {"derateFlag": 1, "chargeAvailPower": 0, "version": 4}
    assert view["changes"] == [{"time": "t2", "field": "derateFlag", "old": 0, "new": 1, "ac_mode": 2, "power": -799, "inv_temp_c": 52.0}]
    assert view["hours_per_value"]["derateFlag"] == {"0": 0.5, "1": 0.5}
    assert view["hours_per_value"]["chargeAvailPower"] == {"0": 1.0}


def test_a_field_the_set_does_not_report_is_not_watched_and_the_list_is_bounded() -> None:
    w = FieldWatch()
    w.observe({"properties": {"acMode": 2}}, {}, 0.0, "t")
    assert w.view() == {"now": {}, "hours_per_value": {}, "changes": []}
    for i in range(KEEP_CHANGES + 10):
        w.observe({"properties": {"reset": i}}, {}, float(i), f"t{i}")
    assert len(w.view()["changes"]) == KEEP_CHANGES
