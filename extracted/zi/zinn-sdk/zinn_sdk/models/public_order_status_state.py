from enum import StrEnum


class PublicOrderStatusState(StrEnum):
    CLOSED = "closed"
    FAILED = "failed"
    PAID = "paid"
    PAYMENT_DUE = "payment_due"
    PROCESSING = "processing"

    def __str__(self) -> str:
        return str(self.value)
