from enum import StrEnum


class LinkEditItemStatus(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    PENDING = "pending"
    RUNNING = "running"
    STALE = "stale"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
