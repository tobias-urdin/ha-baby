"""Base entity for the HA Baby integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from . import BabyConfigEntry
from .const import DOMAIN


class BabyEntity(Entity):
    """An entity that belongs to one baby."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: BabyConfigEntry, key: str) -> None:
        """Initialize the entity."""
        self.tracker = entry.runtime_data
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="HA Baby",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        """Follow changes to the log."""
        self.async_on_remove(self.tracker.async_add_listener(self.async_write_ha_state))
