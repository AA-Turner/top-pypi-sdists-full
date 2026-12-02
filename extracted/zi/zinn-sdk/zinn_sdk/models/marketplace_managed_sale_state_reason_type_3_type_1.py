from enum import StrEnum


class MarketplaceManagedSaleStateReasonType3Type1(StrEnum):
    ALREADYBOUGHT = "alreadyBought"
    DEALDESKINSTEAD = "dealDeskInstead"
    FXUNAVAILABLE = "fxUnavailable"
    LISTINGCLOSED = "listingClosed"
    NOPRICE = "noPrice"
    NOTBUSINESS = "notBusiness"

    def __str__(self) -> str:
        return str(self.value)
