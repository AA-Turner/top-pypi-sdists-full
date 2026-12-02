from enum import StrEnum


class OrderCardPaymentResultStatus(StrEnum):
    HELD = "held"
    PAID = "paid"
    PAYMENT_FAILED = "payment_failed"
    PROCESSING = "processing"
    REQUIRES_ACTION = "requires_action"

    def __str__(self) -> str:
        return str(self.value)
