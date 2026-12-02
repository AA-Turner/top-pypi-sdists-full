from enum import StrEnum


class SeoOfferCatalogueOffersItemProductsItemKind(StrEnum):
    ACCOUNT = "account"
    AGED = "aged"
    BUNDLE = "bundle"
    CDN = "cdn"
    CREDITS = "credits"
    DOMAIN = "domain"
    EXTRA = "extra"
    MARKET = "market"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
