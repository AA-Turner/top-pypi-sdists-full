from enum import StrEnum


class SiteStandbyCopyState(StrEnum):
    FAILED = "failed"
    NONE = "none"
    PENDING = "pending"
    READY = "ready"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
