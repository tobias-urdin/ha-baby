"""Actions for the HA Baby integration."""

from __future__ import annotations

from datetime import datetime, timedelta

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_AMOUNT,
    ATTR_CONFIG_ENTRY_ID,
    ATTR_DIAPER_TYPE,
    ATTR_DURATION,
    ATTR_FEED_TYPE,
    ATTR_TIME,
    DOMAIN,
    MAX_AMOUNT,
    MAX_NAP_DURATION,
    SERVICE_LOG_DIAPER_CHANGE,
    SERVICE_LOG_FEED,
    SERVICE_LOG_NAP,
    SERVICE_UNDO_LAST_ENTRY,
    DiaperType,
    FeedType,
)
from .tracker import BabyTracker

# Allow for a phone whose clock is slightly ahead of the server.
CLOCK_SKEW = timedelta(minutes=1)

BASE_SCHEMA = vol.Schema({vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string})
LOG_SCHEMA = BASE_SCHEMA.extend({vol.Optional(ATTR_TIME): cv.datetime})
DIAPER_SCHEMA = LOG_SCHEMA.extend(
    {vol.Optional(ATTR_DIAPER_TYPE): vol.Coerce(DiaperType)}
)
FEED_SCHEMA = LOG_SCHEMA.extend(
    {
        vol.Optional(ATTR_AMOUNT): vol.All(
            vol.Coerce(float), vol.Range(min=1, max=MAX_AMOUNT)
        ),
        vol.Optional(ATTR_FEED_TYPE): vol.Coerce(FeedType),
    }
)
NAP_SCHEMA = LOG_SCHEMA.extend(
    {
        vol.Optional(ATTR_DURATION): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=MAX_NAP_DURATION)
        )
    }
)


def _get_tracker(call: ServiceCall) -> BabyTracker:
    """Find the baby the action is for."""
    entries = call.hass.config_entries.async_entries(DOMAIN)
    if entry_id := call.data.get(ATTR_CONFIG_ENTRY_ID):
        entries = [entry for entry in entries if entry.entry_id == entry_id]
    elif len(entries) > 1:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="baby_required"
        )
    if not entries or entries[0].state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="baby_not_found"
        )
    return entries[0].runtime_data


def _get_time(call: ServiceCall) -> datetime | None:
    """Return the requested time in UTC; naive times are local time."""
    if (time := call.data.get(ATTR_TIME)) is None:
        return None
    time = dt_util.as_utc(time)
    if time > dt_util.utcnow() + CLOCK_SKEW:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="time_in_future"
        )
    return time


async def _async_log_feed(call: ServiceCall) -> None:
    await _get_tracker(call).async_log_feed(
        amount=call.data.get(ATTR_AMOUNT),
        feed_type=call.data.get(ATTR_FEED_TYPE),
        time=_get_time(call),
    )


async def _async_log_diaper_change(call: ServiceCall) -> None:
    await _get_tracker(call).async_log_diaper_change(
        diaper_type=call.data.get(ATTR_DIAPER_TYPE), time=_get_time(call)
    )


async def _async_log_nap(call: ServiceCall) -> None:
    await _get_tracker(call).async_log_nap(
        minutes=call.data.get(ATTR_DURATION), end=_get_time(call)
    )


async def _async_undo_last_entry(call: ServiceCall) -> None:
    if not await _get_tracker(call).async_undo():
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="nothing_to_undo"
        )


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""
    hass.services.async_register(
        DOMAIN, SERVICE_LOG_FEED, _async_log_feed, schema=FEED_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LOG_DIAPER_CHANGE,
        _async_log_diaper_change,
        schema=DIAPER_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_LOG_NAP, _async_log_nap, schema=NAP_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_UNDO_LAST_ENTRY, _async_undo_last_entry, schema=BASE_SCHEMA
    )
