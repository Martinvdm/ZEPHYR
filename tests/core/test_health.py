def test_offline_episodes_are_kept_with_start_and_end() -> None:
    """V12: when and how long a set was away (the last 20)."""
    from zephyr_core.health import SetHealth

    h = SetHealth()
    h.record_success(0.0)
    for t in (5.0, 10.0, 15.0):
        h.record_failure(t, "timeout")
    assert h.episodes == [[0.0, None]]
    h.record_success(40.0)
    h.record_success(45.0)
    assert h.online and h.episodes == [[0.0, 45.0]]
