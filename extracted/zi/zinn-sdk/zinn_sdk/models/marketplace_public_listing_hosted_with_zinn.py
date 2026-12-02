from enum import StrEnum


class MarketplacePublicListingHostedWithZinn(StrEnum):
    DOMAIN = "domain"
    SITE = "site"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
