from enum import StrEnum


class MarketplacePayoutState(StrEnum):
    FAILED = "failed"
    HELD = "held"
    PAID = "paid"
    PENDING = "pending"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
