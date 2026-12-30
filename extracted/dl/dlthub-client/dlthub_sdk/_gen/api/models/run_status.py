# Python internals
from enum import StrEnum


class RunStatus(StrEnum):
    CANCELLED = "cancelled"
    CANCELLING = "cancelling"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING = "pending"
    RUNNING = "running"
    SKIPPED = "skipped"
    STARTING = "starting"

    def __str__(self) -> str:
        return str(self.value)
