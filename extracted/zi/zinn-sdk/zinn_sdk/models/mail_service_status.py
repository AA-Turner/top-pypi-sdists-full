from enum import StrEnum


class MailServiceStatus(StrEnum):
    ACTIVE = "active"
    DELETED = "deleted"
    DELETING = "deleting"
    FAILED = "failed"
    PENDING = "pending"
    PROVISIONING = "provisioning"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
