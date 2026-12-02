from enum import StrEnum


class ListAdsTrackingEventsStatus(StrEnum):
    ACCEPTED = "accepted"
    NOT_SENDABLE = "not_sendable"
    REJECTED = "rejected"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
