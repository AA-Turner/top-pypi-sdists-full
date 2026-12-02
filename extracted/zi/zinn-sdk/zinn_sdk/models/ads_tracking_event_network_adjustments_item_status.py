from enum import StrEnum


class AdsTrackingEventNetworkAdjustmentsItemStatus(StrEnum):
    CLOSED = "closed"
    FAILED = "failed"
    PENDING = "pending"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
