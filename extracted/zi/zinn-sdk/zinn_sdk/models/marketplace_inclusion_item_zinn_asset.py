from enum import StrEnum


class MarketplaceInclusionItemZinnAsset(StrEnum):
    DOMAIN = "domain"
    REGISTRANT = "registrant"
    SITE = "site"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
