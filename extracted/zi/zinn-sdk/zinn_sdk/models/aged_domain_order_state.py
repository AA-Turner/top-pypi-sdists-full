from enum import StrEnum


class AgedDomainOrderState(StrEnum):
    CANCELLED = "cancelled"
    DELIVERED = "delivered"
    EXPIRED = "expired"
    HOLDING = "holding"
    ORDERED = "ordered"
    PAID = "paid"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
