from enum import StrEnum


class SeoOfferOrderStatus(StrEnum):
    AWAITING_PAYMENT = "awaiting_payment"
    BASKET = "basket"
    BRIEF_NEEDED = "brief_needed"
    CANCELLED = "cancelled"
    DELIVERED = "delivered"
    DISPUTED = "disputed"
    DONE = "done"
    EXPIRED = "expired"
    IN_PROGRESS = "in_progress"
    OPENED = "opened"
    PAID = "paid"
    PAYMENT_FAILED = "payment_failed"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
