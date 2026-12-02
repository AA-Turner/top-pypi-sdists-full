from enum import StrEnum


class BackupDownloadPreparingStatus(StrEnum):
    PREPARING = "preparing"

    def __str__(self) -> str:
        return str(self.value)
