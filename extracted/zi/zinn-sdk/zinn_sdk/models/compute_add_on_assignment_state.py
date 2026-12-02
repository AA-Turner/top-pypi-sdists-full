from enum import StrEnum


class ComputeAddOnAssignmentState(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    INSTALLING = "installing"
    PENDING = "pending"
    QUEUED = "queued"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
