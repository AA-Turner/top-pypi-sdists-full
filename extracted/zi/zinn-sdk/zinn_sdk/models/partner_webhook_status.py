from enum import StrEnum


class PartnerWebhookStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
