from enum import StrEnum


class VisibilityTargetProfileLookupStatus(StrEnum):
    COMPLETE = "complete"
    FAILED = "failed"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
