from enum import StrEnum


class SiteDeletionState(StrEnum):
    DELETED = "deleted"
    NONE = "none"
    RUNNING = "running"
    SCHEDULED = "scheduled"
    STALLED = "stalled"

    def __str__(self) -> str:
        return str(self.value)
