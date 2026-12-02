from enum import StrEnum


class ComputePrivateNetworkStatus(StrEnum):
    ACTIVE = "active"
    DELETED = "deleted"
    FAILED = "failed"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
