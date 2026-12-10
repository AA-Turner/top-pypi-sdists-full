from enum import StrEnum


class RunSiteDatabaseAutopilotCleanupResponse409Error(StrEnum):
    BACKUP_REQUIRED = "backup_required"

    def __str__(self) -> str:
        return str(self.value)
