from enum import StrEnum


class MarketplaceDealDeskCaseKind(StrEnum):
    LARGE_DEAL = "large_deal"
    MANAGED_SALE = "managed_sale"

    def __str__(self) -> str:
        return str(self.value)
