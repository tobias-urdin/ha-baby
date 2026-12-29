"""The HA Baby integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .services import async_setup_services
from .tracker import BabyTracker, async_remove_storage

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [Platform.BUTTON, Platform.NUMBER, Platform.SELECT, Platform.SENSOR]

type BabyConfigEntry = ConfigEntry[BabyTracker]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BabyConfigEntry) -> bool:
    """Set up one baby."""
    tracker = BabyTracker(hass, entry.entry_id)
    await tracker.async_load()
    entry.runtime_data = tracker

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(tracker.async_start_ticking())
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BabyConfigEntry) -> bool:
    """Unload one baby."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        # Flush a selection change that is still waiting to be written.
        await entry.runtime_data.async_save()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: BabyConfigEntry) -> None:
    """Delete the log when a baby is removed."""
    await async_remove_storage(hass, entry.entry_id)
