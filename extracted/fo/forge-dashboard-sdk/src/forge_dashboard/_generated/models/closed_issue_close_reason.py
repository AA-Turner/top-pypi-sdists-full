from enum import StrEnum

class ClosedIssueCloseReason(StrEnum):
    COMPLETED = "completed"
    NOT_PLANNED = "not_planned"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
