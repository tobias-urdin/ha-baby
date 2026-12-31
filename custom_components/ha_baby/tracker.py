"""Storage and bookkeeping for one baby."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_AMOUNT,
    DEFAULT_FEED_TYPE,
    DEFAULT_NAP_DURATION,
    DOMAIN,
    DiaperType,
    FeedType,
)

STORAGE_VERSION = 1
SELECTION_SAVE_DELAY = 5


@dataclass(frozen=True, slots=True)
class Feed:
    """A single feed."""

    time: datetime
    amount: float
    feed_type: FeedType


@dataclass(frozen=True, slots=True)
class DiaperChange:
    """A single diaper change."""

    time: datetime
    # None when the type was not given, as in entries from version 0.1.0.
    diaper_type: DiaperType | None = None


@dataclass(frozen=True, slots=True)
class Nap:
    """A single nap."""

    start: datetime
    minutes: int

    @property
    def time(self) -> datetime:
        """Return when the nap ended, which is what decides its day and order."""
        return self.start + timedelta(minutes=self.minutes)


type Entry = Feed | DiaperChange | Nap


def _entry_to_dict(entry: Entry) -> dict[str, Any]:
    if isinstance(entry, Feed):
        return {
            "kind": "feed",
            "time": entry.time.isoformat(),
            "amount": entry.amount,
            "feed_type": entry.feed_type.value,
        }
    if isinstance(entry, Nap):
        return {
            "kind": "nap",
            "start": entry.start.isoformat(),
            "minutes": entry.minutes,
        }
    return {
        "kind": "diaper",
        "time": entry.time.isoformat(),
        "diaper_type": entry.diaper_type.value if entry.diaper_type else None,
    }


def _entry_from_dict(data: dict[str, Any]) -> Entry:
    if data["kind"] == "nap":
        return Nap(datetime.fromisoformat(data["start"]), data["minutes"])
    time = datetime.fromisoformat(data["time"])
    if data["kind"] == "feed":
        return Feed(time, data["amount"], FeedType(data["feed_type"]))
    diaper_type = data.get("diaper_type")
    return DiaperChange(time, DiaperType(diaper_type) if diaper_type else None)


def _store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")


async def async_remove_storage(hass: HomeAssistant, entry_id: str) -> None:
    """Delete everything stored for a baby."""
    await _store(hass, entry_id).async_remove()


class BabyTracker:
    """Keep the log of one baby and tell entities when it changes."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize the tracker."""
        self._hass = hass
        self._store = _store(hass, entry_id)
        self._listeners: set[CALLBACK_TYPE] = set()
        # Kept in the order entries were logged, which can differ from the
        # order they happened in because entries may be backdated. When two have
        # the same time, the one logged last counts as the latest.
        self._entries: list[Entry] = []
        # What the next press of "Log feed" or "Log nap" will record.
        self.selected_amount: float = DEFAULT_AMOUNT
        self.selected_feed_type: FeedType = DEFAULT_FEED_TYPE
        self.selected_nap_minutes: int = DEFAULT_NAP_DURATION

    async def async_load(self) -> None:
        """Load the log from disk."""
        if (data := await self._store.async_load()) is None:
            return
        self._entries = [_entry_from_dict(item) for item in data["entries"]]
        self.selected_amount = data["selected_amount"]
        self.selected_feed_type = FeedType(data["selected_feed_type"])
        # Missing in data saved before version 0.3.0.
        self.selected_nap_minutes = data.get(
            "selected_nap_minutes", DEFAULT_NAP_DURATION
        )

    async def async_save(self) -> None:
        """Write the log to disk now."""
        await self._store.async_save(self._data_to_save())

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        return {
            "entries": [_entry_to_dict(entry) for entry in self._entries],
            "selected_amount": self.selected_amount,
            "selected_feed_type": self.selected_feed_type.value,
            "selected_nap_minutes": self.selected_nap_minutes,
        }

    # -- Notifying entities --------------------------------------------------

    @callback
    def async_start_ticking(self) -> CALLBACK_TYPE:
        """Refresh every minute, for "time since" and the midnight rollover."""

        @callback
        def _tick(_now: datetime) -> None:
            self._async_notify()

        return async_track_time_change(self._hass, _tick, second=0)

    @callback
    def async_add_listener(self, listener: CALLBACK_TYPE) -> Callable[[], None]:
        """Call listener whenever the state may have changed."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def _async_notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    # -- Changing the log ----------------------------------------------------

    @callback
    def async_select_amount(self, amount: float) -> None:
        """Set the amount for the next feed."""
        self.selected_amount = amount
        self._store.async_delay_save(self._data_to_save, SELECTION_SAVE_DELAY)
        self._async_notify()

    @callback
    def async_select_feed_type(self, feed_type: FeedType) -> None:
        """Set the type for the next feed."""
        self.selected_feed_type = feed_type
        self._store.async_delay_save(self._data_to_save, SELECTION_SAVE_DELAY)
        self._async_notify()

    @callback
    def async_select_nap_minutes(self, minutes: int) -> None:
        """Set the duration of the next nap."""
        self.selected_nap_minutes = minutes
        self._store.async_delay_save(self._data_to_save, SELECTION_SAVE_DELAY)
        self._async_notify()

    async def async_log_feed(
        self,
        amount: float | None = None,
        feed_type: FeedType | None = None,
        time: datetime | None = None,
    ) -> None:
        """Log a feed, using the current selection for anything left out."""
        await self._async_log(
            Feed(
                time or dt_util.utcnow(),
                self.selected_amount if amount is None else amount,
                feed_type or self.selected_feed_type,
            )
        )

    async def async_log_diaper_change(
        self,
        diaper_type: DiaperType | None = None,
        time: datetime | None = None,
    ) -> None:
        """Log a diaper change."""
        await self._async_log(DiaperChange(time or dt_util.utcnow(), diaper_type))

    async def async_log_nap(
        self, minutes: int | None = None, end: datetime | None = None
    ) -> None:
        """Log a nap that ended now or at the given time."""
        if minutes is None:
            minutes = self.selected_nap_minutes
        start = (end or dt_util.utcnow()) - timedelta(minutes=minutes)
        await self._async_log(Nap(start, minutes))

    async def _async_log(self, entry: Entry) -> None:
        self._entries.append(entry)
        self._async_notify()
        await self.async_save()

    async def async_undo(self) -> bool:
        """Remove the most recently logged entry, if there is one."""
        if not self._entries:
            return False
        self._entries.pop()
        self._async_notify()
        await self.async_save()
        return True

    # -- Reading the log -----------------------------------------------------

    @property
    def has_entries(self) -> bool:
        """Return whether anything has been logged."""
        return bool(self._entries)

    @property
    def last_feed(self) -> Feed | None:
        """Return the feed that happened most recently."""
        feeds = (e for e in reversed(self._entries) if isinstance(e, Feed))
        return max(feeds, key=lambda e: e.time, default=None)

    @property
    def last_diaper_change(self) -> DiaperChange | None:
        """Return the diaper change that happened most recently."""
        changes = (e for e in reversed(self._entries) if isinstance(e, DiaperChange))
        return max(changes, key=lambda e: e.time, default=None)

    @property
    def last_nap(self) -> Nap | None:
        """Return the nap that ended most recently."""
        naps = (e for e in reversed(self._entries) if isinstance(e, Nap))
        return max(naps, key=lambda e: e.time, default=None)

    @property
    def feeds_today(self) -> list[Feed]:
        """Return the feeds since local midnight."""
        midnight = dt_util.start_of_local_day()
        return [e for e in self._entries if isinstance(e, Feed) and e.time >= midnight]

    @property
    def diaper_changes_today(self) -> list[DiaperChange]:
        """Return the diaper changes since local midnight."""
        midnight = dt_util.start_of_local_day()
        return [
            e
            for e in self._entries
            if isinstance(e, DiaperChange) and e.time >= midnight
        ]

    @property
    def naps_today(self) -> list[Nap]:
        """Return the naps that ended since local midnight."""
        midnight = dt_util.start_of_local_day()
        return [e for e in self._entries if isinstance(e, Nap) and e.time >= midnight]

    @property
    def nap_minutes_today(self) -> int:
        """Return the total length of the naps that ended since local midnight."""
        return sum(nap.minutes for nap in self.naps_today)

    def amount_today(self, feed_type: FeedType | None = None) -> float:
        """Return the amount fed since local midnight, optionally of one type."""
        return sum(
            feed.amount
            for feed in self.feeds_today
            if feed_type is None or feed.feed_type is feed_type
        )

    def diapers_today(self, diaper_type: DiaperType) -> int:
        """Return how many diapers today were wet or dirty; "both" counts as each."""
        return sum(
            change.diaper_type in (diaper_type, DiaperType.BOTH)
            for change in self.diaper_changes_today
        )
