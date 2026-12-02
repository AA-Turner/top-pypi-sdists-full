from enum import StrEnum


class ArchivePlatformState(StrEnum):
    ERROR = "error"
    PENDING = "pending"
    READY = "ready"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
