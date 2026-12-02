from enum import StrEnum


class MigrationJobStatus(StrEnum):
    CANCELLED = "cancelled"
    FAILED = "failed"
    HOLDING = "holding"
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"

    def __str__(self) -> str:
        return str(self.value)
