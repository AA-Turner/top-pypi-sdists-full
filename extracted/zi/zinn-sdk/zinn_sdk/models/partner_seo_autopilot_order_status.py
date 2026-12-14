from enum import StrEnum


class PartnerSeoAutopilotOrderStatus(StrEnum):
    CANCELLED = "cancelled"
    DELIVERED = "delivered"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"

    def __str__(self) -> str:
        return str(self.value)
