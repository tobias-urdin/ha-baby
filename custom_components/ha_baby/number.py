"""Number platform: how much the next feed is."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity
from homeassistant.const import UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BabyConfigEntry
from .const import AMOUNT_STEP, MAX_AMOUNT, MIN_AMOUNT
from .entity import BabyEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BabyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the number."""
    async_add_entities([FeedAmountNumber(entry, "feed_amount")])


class FeedAmountNumber(BabyEntity, NumberEntity):
    """The amount the "Log feed" button will record."""

    _attr_device_class = NumberDeviceClass.VOLUME
    _attr_native_unit_of_measurement = UnitOfVolume.MILLILITERS
    _attr_native_min_value = MIN_AMOUNT
    _attr_native_max_value = MAX_AMOUNT
    _attr_native_step = AMOUNT_STEP

    @property
    def native_value(self) -> float:
        """Return the selected amount."""
        return self.tracker.selected_amount

    async def async_set_native_value(self, value: float) -> None:
        """Select an amount."""
        self.tracker.async_select_amount(value)
