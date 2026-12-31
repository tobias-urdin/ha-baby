"""Sensor platform: when, how much and how long ago."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTime, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import BabyConfigEntry
from .const import DiaperType, FeedType
from .entity import BabyEntity
from .tracker import BabyTracker, DiaperChange, Feed, Nap


@dataclass(frozen=True, kw_only=True)
class BabySensorDescription(SensorEntityDescription):
    """Describe a sensor."""

    value_fn: Callable[[BabyTracker], datetime | float | str | None]


def _hours(minutes: int) -> float:
    """Convert whole minutes to hours.

    The unit is hours because the frontend then shows "2h 15m", while minutes
    would be shown as "135m". The frontend cuts off partial minutes, so nudge
    the value up slightly to keep 17 minutes from being shown as 16.
    """
    nudge = 1 if minutes % 60 else 0
    return (minutes * 10000 // 60 + nudge) / 10000


def _hours_since(entry: Feed | DiaperChange | Nap | None) -> float | None:
    """Return hours since an entry, in steps of whole minutes."""
    if entry is None:
        return None
    return _hours(max(0, (dt_util.utcnow() - entry.time) // timedelta(minutes=1)))


SENSORS = (
    BabySensorDescription(
        key="last_feed",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda t: t.last_feed.time if t.last_feed else None,
    ),
    BabySensorDescription(
        key="time_since_last_feed",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=4,
        value_fn=lambda t: _hours_since(t.last_feed),
    ),
    BabySensorDescription(
        key="last_feed_amount",
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        suggested_display_precision=0,
        value_fn=lambda t: t.last_feed.amount if t.last_feed else None,
    ),
    BabySensorDescription(
        key="last_feed_type",
        device_class=SensorDeviceClass.ENUM,
        options=[feed_type.value for feed_type in FeedType],
        value_fn=lambda t: t.last_feed.feed_type.value if t.last_feed else None,
    ),
    BabySensorDescription(
        key="last_diaper_change",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda t: t.last_diaper_change.time if t.last_diaper_change else None,
    ),
    BabySensorDescription(
        key="last_diaper_type",
        device_class=SensorDeviceClass.ENUM,
        options=[diaper_type.value for diaper_type in DiaperType],
        value_fn=lambda t: (
            t.last_diaper_change.diaper_type.value
            if t.last_diaper_change and t.last_diaper_change.diaper_type
            else None
        ),
    ),
    BabySensorDescription(
        key="time_since_last_diaper_change",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=4,
        value_fn=lambda t: _hours_since(t.last_diaper_change),
    ),
    BabySensorDescription(
        key="last_nap_start",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda t: t.last_nap.start if t.last_nap else None,
    ),
    BabySensorDescription(
        key="last_nap_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda t: t.last_nap.time if t.last_nap else None,
    ),
    BabySensorDescription(
        key="last_nap_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=4,
        value_fn=lambda t: _hours(t.last_nap.minutes) if t.last_nap else None,
    ),
    BabySensorDescription(
        key="time_since_last_nap",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=4,
        value_fn=lambda t: _hours_since(t.last_nap),
    ),
    BabySensorDescription(
        key="amount_today",
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=0,
        value_fn=lambda t: t.amount_today(),
    ),
    BabySensorDescription(
        key="breastmilk_today",
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=0,
        value_fn=lambda t: t.amount_today(FeedType.BREASTMILK),
    ),
    BabySensorDescription(
        key="formula_today",
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=0,
        value_fn=lambda t: t.amount_today(FeedType.FORMULA),
    ),
    BabySensorDescription(
        key="feeds_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda t: len(t.feeds_today),
    ),
    BabySensorDescription(
        key="diaper_changes_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda t: len(t.diaper_changes_today),
    ),
    BabySensorDescription(
        key="wet_diapers_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda t: t.diapers_today(DiaperType.WET),
    ),
    BabySensorDescription(
        key="dirty_diapers_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda t: t.diapers_today(DiaperType.DIRTY),
    ),
    BabySensorDescription(
        key="naps_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda t: len(t.naps_today),
    ),
    BabySensorDescription(
        key="nap_time_today",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=4,
        value_fn=lambda t: _hours(t.nap_minutes_today),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BabyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(BabySensor(entry, description) for description in SENSORS)


class BabySensor(BabyEntity, SensorEntity):
    """A sensor derived from the log."""

    entity_description: BabySensorDescription

    def __init__(
        self, entry: BabyConfigEntry, description: BabySensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> datetime | float | str | None:
        """Return the current value."""
        return self.entity_description.value_fn(self.tracker)

    @property
    def last_reset(self) -> datetime | None:
        """Return local midnight for the daily totals."""
        if self.entity_description.state_class is SensorStateClass.TOTAL:
            return dt_util.start_of_local_day()
        return None
