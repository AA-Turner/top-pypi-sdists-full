from enum import StrEnum


class AdsSignalValueStatus(StrEnum):
    FAILED = "failed"
    NOT_MEASURED = "not_measured"
    NO_ACTION = "no_action"
    NO_REVENUE = "no_revenue"
    OFF = "off"
    QUEUED = "queued"
    REFUSED = "refused"
    SENT = "sent"
    UNCHANGED = "unchanged"
    UNREADABLE = "unreadable"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
