from enum import StrEnum


class MigrationStatusUpdateStatus(StrEnum):
    CANCELLED = "cancelled"
    PAUSED = "paused"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
