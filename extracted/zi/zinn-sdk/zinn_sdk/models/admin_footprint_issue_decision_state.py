from enum import StrEnum


class AdminFootprintIssueDecisionState(StrEnum):
    FIXED = "fixed"
    FIXING = "fixing"
    OPEN = "open"
    WONTFIX = "wontfix"

    def __str__(self) -> str:
        return str(self.value)
