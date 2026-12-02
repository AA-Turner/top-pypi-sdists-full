from enum import StrEnum


class ConnectorBackupCompletionStatus(StrEnum):
    FAILED = "failed"
    UPLOADED = "uploaded"

    def __str__(self) -> str:
        return str(self.value)
