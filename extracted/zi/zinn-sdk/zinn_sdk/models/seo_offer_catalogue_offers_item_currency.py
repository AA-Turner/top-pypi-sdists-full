from enum import StrEnum


class SeoOfferCatalogueOffersItemCurrency(StrEnum):
    USD = "USD"

    def __str__(self) -> str:
        return str(self.value)
