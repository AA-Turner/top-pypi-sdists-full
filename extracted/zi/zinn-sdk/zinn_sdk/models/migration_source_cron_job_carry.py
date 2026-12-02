from enum import StrEnum


class MigrationSourceCronJobCarry(StrEnum):
    INVALID = "invalid"
    OLD_PATHS = "old_paths"
    RECREATE = "recreate"

    def __str__(self) -> str:
        return str(self.value)
