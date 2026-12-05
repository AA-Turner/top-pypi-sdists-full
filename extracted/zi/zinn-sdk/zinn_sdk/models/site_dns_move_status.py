from enum import StrEnum


class SiteDnsMoveStatus(StrEnum):
    AWAITING_DELEGATION = "awaiting_delegation"
    COMPLETED = "completed"
    COPYING = "copying"
    CREATING = "creating"
    FAILED = "failed"
    PENDING = "pending"
    ROLLED_BACK = "rolled_back"

    def __str__(self) -> str:
        return str(self.value)
