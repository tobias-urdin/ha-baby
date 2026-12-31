"""Test that the daily totals end up right in long-term statistics (graphs)."""

from datetime import datetime, timedelta

import pytest
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.helpers.recorder import get_instance
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
    do_adhoc_statistics,
)

from custom_components.ha_baby.const import DOMAIN

NAP_TIME = "sensor.alice_nap_time_today"
FORMULA = "sensor.alice_formula_today"
WET = "sensor.alice_wet_diapers_today"


async def test_change_per_day(recorder_mock, hass, freezer):
    await hass.config.async_set_time_zone("Europe/Stockholm")
    midnight = datetime(2026, 1, 15, tzinfo=dt_util.get_default_time_zone())
    freezer.move_to(midnight)
    assert await async_setup_component(hass, "sensor", {})
    entry = MockConfigEntry(domain=DOMAIN, title="Alice", data={"name": "Alice"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await async_wait_recording_done(hass)

    async def log(service, **data):
        await hass.services.async_call(DOMAIN, service, data, blocking=True)

    # Two days in five minute steps, which is how statistics are compiled.
    for step in range(2 * 24 * 12):
        start = midnight + timedelta(minutes=5 * step)
        freezer.move_to(start)
        async_fire_time_changed(hass, start)
        await hass.async_block_till_done()
        freezer.move_to(start + timedelta(minutes=2))
        if start.hour in (0, 8, 23) and start.minute == 55:
            amount = 100 if step < 288 else 150
            await log("log_feed", amount=amount, feed_type="formula")
            await log("log_diaper_change", diaper_type="wet")
            await log("log_nap", duration=50 if step < 288 else 40)
        if start.hour == 12 and start.minute == 0:
            # A mistake that is undone must not be counted.
            await log("log_diaper_change", diaper_type="both")
        if start.hour == 12 and start.minute == 10:
            await log("undo_last_entry")
        await async_wait_recording_done(hass)
        do_adhoc_statistics(hass, start=dt_util.as_utc(start))
        await async_wait_recording_done(hass)

    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        midnight,
        None,
        {FORMULA, NAP_TIME, WET},
        "day",
        None,
        {"change"},
    )
    assert [row["change"] for row in stats[FORMULA]] == [300, 450]
    assert [row["change"] for row in stats[WET]] == [3, 3]
    assert [row["change"] for row in stats[NAP_TIME]] == pytest.approx(
        [2.5, 2], abs=0.001
    )
