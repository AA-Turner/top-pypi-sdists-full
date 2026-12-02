from enum import StrEnum


class OwnPluginUpdateState(StrEnum):
    ERROR = "error"
    PASSED = "passed"
    PLANNED = "planned"
    ROLLBACK_FAILED = "rollback_failed"
    ROLLED_BACK = "rolled_back"
    UNPROVABLE = "unprovable"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)
