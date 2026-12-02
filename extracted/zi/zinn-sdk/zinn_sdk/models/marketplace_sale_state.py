from enum import StrEnum


class MarketplaceSaleState(StrEnum):
    ACCEPTED = "accepted"
    AWAITING_DELIVERY = "awaiting_delivery"
    CANCELLED = "cancelled"
    DELIVERED = "delivered"
    DISPUTED = "disputed"
    REFUNDED = "refunded"
    REVISION_REQUESTED = "revision_requested"

    def __str__(self) -> str:
        return str(self.value)
