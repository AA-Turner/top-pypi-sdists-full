from enum import StrEnum


class CardReuseOfferBasis(StrEnum):
    BILLING = "billing"
    CARD = "card"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
