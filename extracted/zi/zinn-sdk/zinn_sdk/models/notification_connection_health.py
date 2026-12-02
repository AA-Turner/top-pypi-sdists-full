from enum import StrEnum


class NotificationConnectionHealth(StrEnum):
    FAILING = "failing"
    HEALTHY = "healthy"
    IDLE = "idle"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
