from enum import StrEnum


class ProDiscountOfferState(StrEnum):
    ACTIVE = "active"
    AVAILABLE = "available"
    REDEEMED = "redeemed"

    def __str__(self) -> str:
        return str(self.value)
