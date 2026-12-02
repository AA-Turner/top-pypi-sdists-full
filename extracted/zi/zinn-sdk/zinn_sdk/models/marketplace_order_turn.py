from enum import StrEnum


class MarketplaceOrderTurn(StrEnum):
    BUYER = "buyer"
    NOBODY = "nobody"
    SELLER = "seller"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
