from enum import StrEnum


class BackupStatus(StrEnum):
    EXPIRED = "expired"
    FAILED = "failed"
    ON_HOST = "on_host"
    PENDING = "pending"
    RUNNING = "running"
    STORED = "stored"

    def __str__(self) -> str:
        return str(self.value)
