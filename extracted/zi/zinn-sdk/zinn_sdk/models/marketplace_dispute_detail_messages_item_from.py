from enum import StrEnum


class MarketplaceDisputeDetailMessagesItemFrom(StrEnum):
    BUYER = "buyer"
    SELLER = "seller"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
