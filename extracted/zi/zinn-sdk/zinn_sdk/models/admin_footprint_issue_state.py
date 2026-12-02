from enum import StrEnum


class AdminFootprintIssueState(StrEnum):
    FIXED = "fixed"
    FIXING = "fixing"
    OPEN = "open"
    WONTFIX = "wontfix"

    def __str__(self) -> str:
        return str(self.value)
