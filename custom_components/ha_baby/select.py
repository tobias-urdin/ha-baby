"""Select platform: what the next feed is."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BabyConfigEntry
from .const import FeedType
from .entity import BabyEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BabyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the select."""
    async_add_entities([FeedTypeSelect(entry, "feed_type")])


class FeedTypeSelect(BabyEntity, SelectEntity):
    """The type the "Log feed" button will record."""

    _attr_options = [feed_type.value for feed_type in FeedType]

    @property
    def current_option(self) -> str:
        """Return the selected type."""
        return self.tracker.selected_feed_type.value

    async def async_select_option(self, option: str) -> None:
        """Select a type."""
        self.tracker.async_select_feed_type(FeedType(option))
