from enum import StrEnum


class SeoOfferListingsCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
