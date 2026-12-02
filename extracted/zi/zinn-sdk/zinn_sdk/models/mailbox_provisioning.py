from enum import StrEnum


class MailboxProvisioning(StrEnum):
    MANAGED = "managed"
    SELF_SERVICE = "self_service"

    def __str__(self) -> str:
        return str(self.value)
