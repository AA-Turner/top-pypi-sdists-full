from enum import StrEnum


class StorageBucketStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING = "pending"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
