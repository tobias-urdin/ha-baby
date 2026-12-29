"""Shared fixtures."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_baby.const import DOMAIN


@pytest.fixture(autouse=True)
def _enable_custom_integrations(request):
    """Let Home Assistant load custom_components."""
    if "recorder_mock" in request.fixturenames:
        # The recorder has to be created before anything else uses hass.
        request.getfixturevalue("recorder_mock")
    request.getfixturevalue("enable_custom_integrations")


@pytest.fixture
async def entry(hass, freezer):
    """Set up a baby called Alice at noon local time."""
    await hass.config.async_set_time_zone("Europe/Stockholm")
    freezer.move_to("2026-01-15 11:00:00+00:00")
    entry = MockConfigEntry(domain=DOMAIN, title="Alice", data={"name": "Alice"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
