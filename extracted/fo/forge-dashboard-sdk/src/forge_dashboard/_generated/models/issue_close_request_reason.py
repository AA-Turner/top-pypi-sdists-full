from enum import StrEnum

class IssueCloseRequestReason(StrEnum):
    COMPLETED = "completed"
    NOT_PLANNED = "not_planned"

    def __str__(self) -> str:
        return str(self.value)
