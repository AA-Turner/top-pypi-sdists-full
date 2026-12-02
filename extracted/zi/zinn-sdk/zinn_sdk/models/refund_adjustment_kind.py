from enum import StrEnum


class RefundAdjustmentKind(StrEnum):
    CHARGEBACK = "chargeback"
    DISPUTE_LOST = "dispute_lost"
    REFUND = "refund"

    def __str__(self) -> str:
        return str(self.value)
