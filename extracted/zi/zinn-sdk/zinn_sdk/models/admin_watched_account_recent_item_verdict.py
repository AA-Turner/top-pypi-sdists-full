from enum import StrEnum


class AdminWatchedAccountRecentItemVerdict(StrEnum):
    ERROR = "error"
    HIGH = "high"
    LOW = "low"
    MEDIUM = "medium"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
