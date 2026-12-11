from enum import StrEnum


class ZinnHubDirectPublishOrderState(StrEnum):
    CANCELLED = "cancelled"
    DRAFT = "draft"
    DROPPED = "dropped"
    LIVE = "live"
    REPLACED = "replaced"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
