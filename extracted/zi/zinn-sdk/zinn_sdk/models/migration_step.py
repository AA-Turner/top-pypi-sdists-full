from enum import StrEnum


class MigrationStep(StrEnum):
    CUTOVER = "cutover"
    FINISH = "finish"
    FREEZE = "freeze"
    PLAN = "plan"
    RELEASE = "release"
    RESTORE = "restore"
    ROLLBACK = "rollback"
    SETTLE = "settle"
    SNAPSHOT = "snapshot"
    TRANSFER = "transfer"
    VERIFY = "verify"

    def __str__(self) -> str:
        return str(self.value)
