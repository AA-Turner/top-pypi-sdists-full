from enum import StrEnum


class SeoOfferCatalogueCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
