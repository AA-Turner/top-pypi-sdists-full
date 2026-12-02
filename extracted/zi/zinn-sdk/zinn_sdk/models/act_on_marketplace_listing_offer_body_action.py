from enum import StrEnum


class ActOnMarketplaceListingOfferBodyAction(StrEnum):
    ACCEPT = "accept"
    COUNTER = "counter"
    DECLINE = "decline"
    WITHDRAW = "withdraw"

    def __str__(self) -> str:
        return str(self.value)
