from enum import StrEnum


class MarketplacePurchaseAssetKind(StrEnum):
    DOMAIN = "domain"

    def __str__(self) -> str:
        return str(self.value)
