from enum import StrEnum


class ManagedDatabaseStatus(StrEnum):
    AVAILABLE = "available"
    DELETED = "deleted"
    DELETING = "deleting"
    FAILED = "failed"
    PROVISIONING = "provisioning"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
