from enum import StrEnum

class MilestoneIssuesMilestoneState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
