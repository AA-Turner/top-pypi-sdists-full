from enum import StrEnum


class SeoGoogleLinkStatus(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"
    NONE = "none"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
