from enum import StrEnum


class SiteStatus(StrEnum):
    ACTIVE = "active"
    DELETED = "deleted"
    DELETING = "deleting"
    FAILED = "failed"
    PENDING = "pending"
    PROVISIONING = "provisioning"
    QUARANTINED = "quarantined"
    RESTRICTED = "restricted"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
