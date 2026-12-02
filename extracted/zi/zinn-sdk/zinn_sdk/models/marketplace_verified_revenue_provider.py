from enum import StrEnum


class MarketplaceVerifiedRevenueProvider(StrEnum):
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
