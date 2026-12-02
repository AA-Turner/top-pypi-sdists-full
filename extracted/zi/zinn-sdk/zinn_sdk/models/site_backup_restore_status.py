from enum import StrEnum


class SiteBackupRestoreStatus(StrEnum):
    FAILED = "failed"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
