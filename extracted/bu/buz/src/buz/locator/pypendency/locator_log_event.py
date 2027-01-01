from enum import Enum

LOCATOR_LOG_EVENT_FIELD = "buz_locator_event"


class LocatorLogEvent(Enum):
    """The problem behind an error logged by a pypendency locator, set in the `buz_locator_event` field of the record.

    The values are a contract to build monitors on (with a JSON log formatter the field is a top-level attribute):
    they do not change when a message is reworded.
    """

    HANDLER_INDEX_FALLBACK = "handler_index_fallback"
    HANDLER_INDEX_INCOMPLETE = "handler_index_incomplete"
    NO_HANDLER_FOUND = "no_handler_found"
    HANDLER_RESOLUTION_FAILED = "handler_resolution_failed"

    def as_log_extra(self) -> dict[str, str]:
        return {LOCATOR_LOG_EVENT_FIELD: self.value}
