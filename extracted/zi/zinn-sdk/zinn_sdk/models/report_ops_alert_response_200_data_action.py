from enum import StrEnum


class ReportOpsAlertResponse200DataAction(StrEnum):
    DEESCALATED = "deescalated"
    ESCALATED = "escalated"
    NOOP = "noop"
    OPENED = "opened"
    REOPENED = "reopened"
    RESOLVED = "resolved"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)
