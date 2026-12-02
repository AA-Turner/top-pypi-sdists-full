from enum import StrEnum


class WordPressFleetSiteSsl(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    NONE = "none"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
