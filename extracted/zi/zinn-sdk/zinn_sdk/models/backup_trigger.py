from enum import StrEnum


class BackupTrigger(StrEnum):
    CLONE = "clone"
    HOURLY = "hourly"
    MANUAL = "manual"
    PRE_CHANGE = "pre_change"
    PRE_DEPLOY = "pre_deploy"
    PRE_MIGRATION = "pre_migration"
    PRE_RESTORE = "pre_restore"
    SCHEDULED = "scheduled"

    def __str__(self) -> str:
        return str(self.value)
