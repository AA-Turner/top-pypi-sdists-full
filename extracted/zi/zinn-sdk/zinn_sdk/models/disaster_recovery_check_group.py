from enum import StrEnum


class DisasterRecoveryCheckGroup(StrEnum):
    BACKUP = "backup"
    DRILL = "drill"
    ESCROW = "escrow"
    OFFSITE = "offsite"

    def __str__(self) -> str:
        return str(self.value)
