from enum import StrEnum


class AbuseStatus(StrEnum):
    EXPIRED = "expired"
    NOTIFIED = "notified"
    OPEN = "open"
    REJECTED = "rejected"
    RESOLVED = "resolved"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
