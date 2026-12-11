from enum import StrEnum


class ZinnHubSeoAutopilotOrderStatus(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    PAID = "paid"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
