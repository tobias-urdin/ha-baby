"""Tests for HA Baby."""

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.ha_baby.const import DOMAIN


def state(hass, entity_id):
    return hass.states.get(entity_id).state


async def press(hass, name):
    await hass.services.async_call(
        "button", "press", {"entity_id": f"button.alice_{name}"}, blocking=True
    )


async def log(hass, service, **data):
    await hass.services.async_call(DOMAIN, service, data, blocking=True)


async def advance(hass, freezer, **delta):
    freezer.tick(timedelta(**delta))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()


async def test_config_flow(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "  "}
    )
    assert result["errors"] == {"name": "name_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": " Alice "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Alice"
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={"name": "Alice"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_empty(hass, entry):
    assert state(hass, "sensor.alice_last_feed") == "unknown"
    assert state(hass, "sensor.alice_time_since_last_feed") == "unknown"
    assert state(hass, "sensor.alice_last_diaper_change") == "unknown"
    assert state(hass, "sensor.alice_feeds_today") == "0"
    assert state(hass, "button.alice_undo_last_entry") == "unavailable"


async def test_log_feed_with_selection(hass, entry, freezer):
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.alice_feed_amount", "value": 120},
        blocking=True,
    )
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.alice_feed_type", "option": "formula"},
        blocking=True,
    )
    await press(hass, "log_feed")

    assert state(hass, "sensor.alice_last_feed") == "2026-01-15T11:00:00+00:00"
    assert float(state(hass, "sensor.alice_last_feed_amount")) == 120
    assert state(hass, "sensor.alice_last_feed_type") == "formula"
    assert float(state(hass, "sensor.alice_amount_today")) == 120
    assert float(state(hass, "sensor.alice_time_since_last_feed")) == 0
    assert state(hass, "sensor.alice_last_diaper_change") == "unknown"

    await advance(hass, freezer, hours=2, minutes=15)
    assert float(state(hass, "sensor.alice_time_since_last_feed")) == pytest.approx(
        2.25, abs=0.001
    )


async def test_time_since_keeps_whole_minutes(hass, entry, freezer):
    """The frontend shows floor(60 * fraction), which must not lose a minute."""
    await press(hass, "log_feed")
    for minutes in range(1, 200):
        await advance(hass, freezer, minutes=1)
        hours = float(state(hass, "sensor.alice_time_since_last_feed"))
        assert divmod(minutes, 60) == (int(hours), int(60 * (hours - int(hours))))


async def test_log_diaper_and_undo(hass, entry, freezer):
    await press(hass, "log_wet_diaper")
    await advance(hass, freezer, minutes=30)
    assert float(
        state(hass, "sensor.alice_time_since_last_diaper_change")
    ) == pytest.approx(0.5, abs=0.001)

    await press(hass, "log_wet_diaper")
    assert state(hass, "sensor.alice_diaper_changes_today") == "2"
    assert float(state(hass, "sensor.alice_time_since_last_diaper_change")) == 0

    await press(hass, "undo_last_entry")
    assert state(hass, "sensor.alice_diaper_changes_today") == "1"
    assert float(
        state(hass, "sensor.alice_time_since_last_diaper_change")
    ) == pytest.approx(0.5, abs=0.001)

    await log(hass, "undo_last_entry")
    with pytest.raises(ServiceValidationError):
        await log(hass, "undo_last_entry")


async def test_totals_reset_at_local_midnight(hass, entry, freezer):
    await press(hass, "log_feed")
    freezer.move_to("2026-01-15 22:59:00+00:00")
    await advance(hass, freezer, seconds=1)
    assert state(hass, "sensor.alice_feeds_today") == "1"
    freezer.move_to("2026-01-15 23:00:00+00:00")
    await advance(hass, freezer, seconds=1)
    assert state(hass, "sensor.alice_feeds_today") == "0"
    assert float(state(hass, "sensor.alice_amount_today")) == 0
    assert float(state(hass, "sensor.alice_time_since_last_feed")) == 12


async def test_backdating(hass, entry):
    await log(hass, "log_feed", amount=60, feed_type="breastmilk")
    # An older feed counts towards today but does not become the last one.
    # A time without a zone is local time (Stockholm, UTC+1).
    await log(
        hass, "log_feed", amount=100, feed_type="formula", time="2026-01-15 03:15:00"
    )
    assert state(hass, "sensor.alice_last_feed") == "2026-01-15T11:00:00+00:00"
    assert float(state(hass, "sensor.alice_amount_today")) == 160

    await log(hass, "log_diaper_change", time="2026-01-15 03:15:00")
    assert state(hass, "sensor.alice_last_diaper_change") == "2026-01-15T02:15:00+00:00"


async def test_invalid_input(hass, entry):
    with pytest.raises(ServiceValidationError):
        await log(hass, "log_feed", time="2026-01-15 13:00:00")
    for data in ({"amount": 0}, {"amount": 501}, {"feed_type": "juice"}):
        with pytest.raises(vol.Invalid):
            await log(hass, "log_feed", **data)
    with pytest.raises(vol.Invalid):
        await log(hass, "log_diaper_change", diaper_type="clean")
    for duration in (0, 481):
        with pytest.raises(vol.Invalid):
            await log(hass, "log_nap", duration=duration)
    with pytest.raises(ServiceValidationError):
        await log(hass, "log_nap", time="2026-01-15 13:00:00")
    assert state(hass, "sensor.alice_feeds_today") == "0"


async def test_two_babies(hass, entry):
    other = MockConfigEntry(domain=DOMAIN, title="Bob", data={"name": "Bob"})
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await log(hass, "log_feed")
    await log(hass, "log_feed", config_entry_id=other.entry_id)
    assert state(hass, "sensor.bob_feeds_today") == "1"
    assert state(hass, "sensor.alice_feeds_today") == "0"


async def test_persistence_and_removal(hass, entry, hass_storage):
    await press(hass, "log_feed")
    await press(hass, "log_wet_diaper")
    # Reload straight after a selection change, before its delayed save.
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.alice_feed_amount", "value": 150},
        blocking=True,
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert state(hass, "sensor.alice_last_feed") == "2026-01-15T11:00:00+00:00"
    assert float(state(hass, "sensor.alice_last_feed_amount")) == 90
    assert state(hass, "sensor.alice_diaper_changes_today") == "1"
    assert float(state(hass, "number.alice_feed_amount")) == 150

    key = f"{DOMAIN}.{entry.entry_id}"
    assert key in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    assert key not in hass_storage


async def test_diaper_types(hass, entry, freezer):
    for name, expected in (
        ("wet", "wet"),
        ("dirty", "dirty"),
        ("wet_and_dirty", "both"),
    ):
        await press(hass, f"log_{name}_diaper")
        assert state(hass, "sensor.alice_last_diaper_type") == expected
        await advance(hass, freezer, minutes=1)
    assert state(hass, "sensor.alice_diaper_changes_today") == "3"
    assert state(hass, "sensor.alice_wet_diapers_today") == "2"
    assert state(hass, "sensor.alice_dirty_diapers_today") == "2"

    await log(hass, "log_diaper_change", diaper_type="wet")
    assert state(hass, "sensor.alice_wet_diapers_today") == "3"
    await log(hass, "log_diaper_change")
    assert state(hass, "sensor.alice_last_diaper_type") == "unknown"
    assert state(hass, "sensor.alice_diaper_changes_today") == "5"


async def test_amount_per_type(hass, entry):
    await log(hass, "log_feed", amount=60, feed_type="breastmilk")
    await log(hass, "log_feed", amount=100, feed_type="formula")
    assert float(state(hass, "sensor.alice_breast_milk_today")) == 60
    assert float(state(hass, "sensor.alice_formula_today")) == 100
    assert float(state(hass, "sensor.alice_amount_today")) == 160


async def test_loads_log_from_first_version(hass, hass_storage):
    """Version 0.1.0 did not record the diaper type."""
    entry = MockConfigEntry(domain=DOMAIN, title="Alice", data={"name": "Alice"})
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {
            "entries": [{"kind": "diaper", "time": "2026-01-15T11:00:00+00:00"}],
            "selected_amount": 90,
            "selected_feed_type": "formula",
        },
    }
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "sensor.alice_last_diaper_change") == "2026-01-15T11:00:00+00:00"
    assert state(hass, "sensor.alice_last_diaper_type") == "unknown"
    assert float(state(hass, "number.alice_nap_duration")) == 45


async def test_nap(hass, entry, freezer):
    assert state(hass, "sensor.alice_last_nap_start") == "unknown"
    assert state(hass, "sensor.alice_time_since_last_nap") == "unknown"
    assert float(state(hass, "sensor.alice_nap_time_today")) == 0

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.alice_nap_duration", "value": 90},
        blocking=True,
    )
    await press(hass, "log_nap")
    assert state(hass, "sensor.alice_last_nap_start") == "2026-01-15T09:30:00+00:00"
    assert state(hass, "sensor.alice_last_nap_end") == "2026-01-15T11:00:00+00:00"
    assert float(state(hass, "sensor.alice_last_nap_duration")) == pytest.approx(
        1.5, abs=0.001
    )
    assert float(state(hass, "sensor.alice_time_since_last_nap")) == 0

    # An earlier nap counts towards today but does not become the last one.
    await log(hass, "log_nap", duration=30, time="2026-01-15 08:00:00")
    await advance(hass, freezer, hours=2)
    assert state(hass, "sensor.alice_last_nap_start") == "2026-01-15T09:30:00+00:00"
    assert float(state(hass, "sensor.alice_time_since_last_nap")) == 2
    assert state(hass, "sensor.alice_naps_today") == "2"
    assert float(state(hass, "sensor.alice_nap_time_today")) == 2

    await press(hass, "undo_last_entry")
    assert state(hass, "sensor.alice_naps_today") == "1"

    # The nap and the selected duration survive a reload.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "sensor.alice_last_nap_start") == "2026-01-15T09:30:00+00:00"
    assert float(state(hass, "number.alice_nap_duration")) == 90


async def test_nap_across_midnight_counts_on_the_day_it_ended(hass, entry, freezer):
    freezer.move_to("2026-01-15 23:20:00+00:00")  # 00:20 local time
    await log(hass, "log_nap", duration=60)
    assert state(hass, "sensor.alice_last_nap_start") == "2026-01-15T22:20:00+00:00"
    assert state(hass, "sensor.alice_naps_today") == "1"
    assert float(state(hass, "sensor.alice_nap_time_today")) == 1
