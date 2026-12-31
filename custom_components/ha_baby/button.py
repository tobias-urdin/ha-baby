"""Button platform: log feeds, diaper changes and naps."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BabyConfigEntry
from .const import DiaperType
from .entity import BabyEntity
from .tracker import BabyTracker


@dataclass(frozen=True, kw_only=True)
class BabyButtonDescription(ButtonEntityDescription):
    """Describe a button."""

    press_fn: Callable[[BabyTracker], Awaitable[object]]
    available_fn: Callable[[BabyTracker], bool] = lambda tracker: True


BUTTONS = (
    BabyButtonDescription(
        key="log_feed", press_fn=lambda tracker: tracker.async_log_feed()
    ),
    BabyButtonDescription(
        key="log_wet_diaper",
        press_fn=lambda tracker: tracker.async_log_diaper_change(DiaperType.WET),
    ),
    BabyButtonDescription(
        key="log_dirty_diaper",
        press_fn=lambda tracker: tracker.async_log_diaper_change(DiaperType.DIRTY),
    ),
    BabyButtonDescription(
        key="log_wet_and_dirty_diaper",
        press_fn=lambda tracker: tracker.async_log_diaper_change(DiaperType.BOTH),
    ),
    BabyButtonDescription(
        key="log_nap", press_fn=lambda tracker: tracker.async_log_nap()
    ),
    BabyButtonDescription(
        key="undo_last_entry",
        press_fn=lambda tracker: tracker.async_undo(),
        available_fn=lambda tracker: tracker.has_entries,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BabyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    async_add_entities(BabyButton(entry, description) for description in BUTTONS)


class BabyButton(BabyEntity, ButtonEntity):
    """A button that changes the log."""

    entity_description: BabyButtonDescription

    def __init__(
        self, entry: BabyConfigEntry, description: BabyButtonDescription
    ) -> None:
        """Initialize the button."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        """Return whether pressing the button does anything."""
        return self.entity_description.available_fn(self.tracker)

    async def async_press(self) -> None:
        """Handle the press."""
        await self.entity_description.press_fn(self.tracker)
