from enum import StrEnum


class OfferPriceFromType0Interval(StrEnum):
    MONTHLY = "monthly"

    def __str__(self) -> str:
        return str(self.value)
