from enum import StrEnum


class SiteMigrationSafetyBackupState(StrEnum):
    FAILED = "failed"
    NOT_NEEDED = "not_needed"
    PENDING = "pending"
    TAKEN = "taken"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
