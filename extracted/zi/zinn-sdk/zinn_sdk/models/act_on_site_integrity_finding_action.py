from enum import StrEnum


class ActOnSiteIntegrityFindingAction(StrEnum):
    DISMISS = "dismiss"
    REPAIR = "repair"
    RESTORE_BACKUP = "restore_backup"
    UNDO = "undo"

    def __str__(self) -> str:
        return str(self.value)
