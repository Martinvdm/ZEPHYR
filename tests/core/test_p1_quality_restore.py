"""The P1 stale count survives a restart (OPDRACHT-herstart-standby, klein punt)."""

from __future__ import annotations

from zephyr_core.engine import ZephyrEngine


def test_stale_events_survive_export_and_restore() -> None:
    e = ZephyrEngine()
    e._stale_events.extend([100.0, 5000.0, 90_000.0])
    stored = e.stale_export(now=90_100.0, wall=1_000_000.0)
    assert len(stored) == 2  # the one of more than 24 h ago is gone
    fresh = ZephyrEngine()
    fresh.stale_restore(stored, now=50.0, wall=1_000_030.0)
    assert len(fresh._stale_events) == 2
    assert fresh.p1_profile_view(60.0)["stale_24h"] == 2
