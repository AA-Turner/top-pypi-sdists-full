from enum import StrEnum


class OpsAlertEventKind(StrEnum):
    ACKNOWLEDGED = "acknowledged"
    DEESCALATED = "deescalated"
    ESCALATED = "escalated"
    OPENED = "opened"
    REOPENED = "reopened"
    RESOLVED = "resolved"

    def __str__(self) -> str:
        return str(self.value)
