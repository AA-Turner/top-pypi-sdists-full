from enum import StrEnum


class MarketplaceHandoverItemState(StrEnum):
    CONFIRMED = "confirmed"
    FLAGGED = "flagged"
    PENDING = "pending"
    TRANSFERRED = "transferred"

    def __str__(self) -> str:
        return str(self.value)
