from enum import StrEnum


class AdminGoogleAdsFindingStatus(StrEnum):
    APPLIED = "applied"
    DISMISSED = "dismissed"
    OPEN = "open"
    RESOLVED = "resolved"
    UNDONE = "undone"
    WATCHING = "watching"

    def __str__(self) -> str:
        return str(self.value)
