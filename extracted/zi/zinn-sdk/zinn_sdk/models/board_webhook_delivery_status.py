from enum import StrEnum


class BoardWebhookDeliveryStatus(StrEnum):
    DELIVERED = "delivered"
    EXHAUSTED = "exhausted"
    FAILED = "failed"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
