from enum import StrEnum


class CardReuseOfferReason(StrEnum):
    MARKET = "market"
    RESELLER = "reseller"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
