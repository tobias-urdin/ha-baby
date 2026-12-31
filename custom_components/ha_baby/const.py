"""Constants for the HA Baby integration."""

from enum import StrEnum

DOMAIN = "ha_baby"

ATTR_AMOUNT = "amount"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_DIAPER_TYPE = "diaper_type"
ATTR_DURATION = "duration"
ATTR_FEED_TYPE = "feed_type"
ATTR_TIME = "time"

SERVICE_LOG_DIAPER_CHANGE = "log_diaper_change"
SERVICE_LOG_FEED = "log_feed"
SERVICE_LOG_NAP = "log_nap"
SERVICE_UNDO_LAST_ENTRY = "undo_last_entry"

DEFAULT_AMOUNT = 90
MIN_AMOUNT = 5
MAX_AMOUNT = 500
AMOUNT_STEP = 5

# Minutes
DEFAULT_NAP_DURATION = 45
MIN_NAP_DURATION = 5
MAX_NAP_DURATION = 480
NAP_DURATION_STEP = 5


class FeedType(StrEnum):
    """What the baby was fed."""

    BREASTMILK = "breastmilk"
    FORMULA = "formula"


class DiaperType(StrEnum):
    """What was in the diaper."""

    WET = "wet"
    DIRTY = "dirty"
    BOTH = "both"


DEFAULT_FEED_TYPE = FeedType.BREASTMILK
