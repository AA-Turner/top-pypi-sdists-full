from enum import StrEnum


class SeoOfferCatalogueOffersItemProductsItemAudience(StrEnum):
    ELSEWHERE = "elsewhere"
    HOSTED = "hosted"

    def __str__(self) -> str:
        return str(self.value)
