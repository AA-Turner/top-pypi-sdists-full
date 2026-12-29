from enum import StrEnum


class ContainerBackupStatus(StrEnum):
    DONE = "done"
    FAILED = "failed"
    PENDING = "pending"
    RESTORING = "restoring"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
