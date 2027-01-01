from enum import StrEnum


class NotificationLevel(StrEnum):
    ACTIONABLE = "actionable"
    ACTIVITY = "activity"
    CRITICAL = "critical"
    DIGEST = "digest"

    def __str__(self) -> str:
        return str(self.value)
