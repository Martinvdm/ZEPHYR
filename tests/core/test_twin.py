def test_twin_wakes_after_the_models_start_time() -> None:
    from zephyr_core.settings import Settings
    from zephyr_core.twin import TwinSet

    twin = TwinSet(Settings())
    twin.startup_time = 10.0
    twin.apply(0.0, {"acMode": 1, "inputLimit": 800, "outputLimit": 0, "smartMode": 1})
    assert twin._target(5.0) == 0.0
    assert twin._target(10.5) == 800.0
    plain = TwinSet(Settings())
    plain.apply(0.0, {"acMode": 1, "inputLimit": 800, "outputLimit": 0, "smartMode": 1})
    assert plain._target(3.0) == 800.0  # the setting's 2.5 s
