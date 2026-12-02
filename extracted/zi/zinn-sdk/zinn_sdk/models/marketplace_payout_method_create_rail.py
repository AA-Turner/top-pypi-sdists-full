from enum import StrEnum


class MarketplacePayoutMethodCreateRail(StrEnum):
    CRYPTO = "crypto"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
