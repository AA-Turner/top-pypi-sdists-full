from enum import StrEnum


class TopUpAndPayResultOutcome(StrEnum):
    FAILED = "failed"
    PAID = "paid"
    PENDING = "pending"
    REQUIRES_ACTION = "requires_action"

    def __str__(self) -> str:
        return str(self.value)
