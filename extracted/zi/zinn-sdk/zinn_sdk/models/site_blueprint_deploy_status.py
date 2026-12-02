from enum import StrEnum


class SiteBlueprintDeployStatus(StrEnum):
    DONE = "done"
    FAILED = "failed"
    PENDING = "pending"
    RESTORING = "restoring"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
