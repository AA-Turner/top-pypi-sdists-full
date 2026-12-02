from enum import StrEnum


class MigrationMode(StrEnum):
    CONSISTENT_READONLY = "consistent_readonly"
    FAST_DIFFERENTIAL = "fast_differential"
    FROM_BACKUP = "from_backup"

    def __str__(self) -> str:
        return str(self.value)
