from enum import StrEnum


class ComputeServerMailDomainsItemStatusType3Type1(StrEnum):
    ACTIVE = "active"
    DELETING = "deleting"
    FAILED = "failed"
    PENDING = "pending"
    PROVISIONING = "provisioning"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
