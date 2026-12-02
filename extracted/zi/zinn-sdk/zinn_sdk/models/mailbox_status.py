from enum import StrEnum


class MailboxStatus(StrEnum):
    ACTIVE = "active"
    DELETING = "deleting"
    FAILED = "failed"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
