from enum import StrEnum


class AdminListPlatformErrorsStatus(StrEnum):
    ACKNOWLEDGED = "acknowledged"
    NEW = "new"
    RESOLVED = "resolved"

    def __str__(self) -> str:
        return str(self.value)
