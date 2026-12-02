from enum import StrEnum


class ActOnPluginGuardHitAction(StrEnum):
    DISMISS = "dismiss"
    QUARANTINE = "quarantine"
    RESTORE = "restore"
    RETRACT = "retract"

    def __str__(self) -> str:
        return str(self.value)
