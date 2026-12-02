from enum import StrEnum


class ListPublicTldPricingOrder(StrEnum):
    POPULARITY = "popularity"
    TLD = "tld"

    def __str__(self) -> str:
        return str(self.value)
