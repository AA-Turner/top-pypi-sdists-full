from enum import StrEnum


class OrderStatus(StrEnum):
    CANCELED = "canceled"
    COMPLETED = "completed"
    DRAFT = "draft"
    FULFILLING = "fulfilling"
    PAID = "paid"
    PARTIALLY_FULFILLED = "partially_fulfilled"
    PAYMENT_FAILED = "payment_failed"
    PENDING_PAYMENT = "pending_payment"
    REFUNDED = "refunded"
    REFUNDING = "refunding"

    def __str__(self) -> str:
        return str(self.value)
