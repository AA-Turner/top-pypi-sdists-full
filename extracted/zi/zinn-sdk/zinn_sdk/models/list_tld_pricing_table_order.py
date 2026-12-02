from enum import StrEnum


class ListTldPricingTableOrder(StrEnum):
    POPULARITY = "popularity"
    TLD = "tld"

    def __str__(self) -> str:
        return str(self.value)
