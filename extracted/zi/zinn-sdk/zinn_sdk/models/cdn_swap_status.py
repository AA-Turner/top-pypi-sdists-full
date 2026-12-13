from enum import StrEnum


class CdnSwapStatus(StrEnum):
    AWAITING_DELEGATION = "awaiting_delegation"
    COMPLETED = "completed"
    CREATING = "creating"
    FAILED = "failed"
    MOVED_BACK = "moved_back"
    PENDING = "pending"
    REPOINTING = "repointing"
    ROLLED_BACK = "rolled_back"

    def __str__(self) -> str:
        return str(self.value)
