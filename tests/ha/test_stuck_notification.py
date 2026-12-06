"""OPDRACHT-set-hangt-tekort-en-herstart §2.2: a notification after 10 min stuck, gone when it ends."""

from __future__ import annotations

import time
from unittest.mock import patch

from homeassistant.core import HomeAssistant

from custom_components.zephyr.const import DOMAIN
from custom_components.zephyr.core.shortfall import Period, ShortfallWatch

from .conftest import FakeSets
from .test_shadow import _install_with_p1


async def test_a_stuck_set_gets_a_notification_that_goes_away(hass: HomeAssistant, fake_sets: FakeSets) -> None:
    await _install_with_p1(hass, fake_sets)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    control = entry.runtime_data.control
    key, coordinator = next(iter(entry.runtime_data.coordinators.items()))
    report = coordinator.data.report
    now = time.monotonic()
    watch = ShortfallWatch()
    watch.period = Period(
        direction=-1,
        start="t",
        start_at=now - 300,
        limit_w=940.0,
        soc_start=97.0,
        temp_start=(23.0, 17.0),
        block_temp=(23.0, 17.0),
        stuck=True,
        asked_w=1400.0,
    )
    with (
        patch("custom_components.zephyr.control.persistent_notification.async_create") as create,
        patch("custom_components.zephyr.control.persistent_notification.async_dismiss") as dismiss,
    ):
        control._notify_stuck(key, coordinator, watch, report, now)
        assert not create.called  # only 5 min
        control._notify_stuck(key, coordinator, watch, report, now + 400)
        assert create.call_count == 1
        text = create.call_args.args[1]
        assert "1400 W" in text and "12 min" in text and text.startswith("Set 1 ")
        control._notify_stuck(key, coordinator, watch, report, now + 460)
        assert create.call_count == 1  # once
        watch.period = None
        control._notify_stuck(key, coordinator, watch, report, now + 500)
        assert dismiss.call_count == 1
        assert [e for e in control.log if e.get("event") == "shortfall" and e.get("phase") == "notified"]
