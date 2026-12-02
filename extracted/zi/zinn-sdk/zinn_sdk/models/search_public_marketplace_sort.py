from enum import StrEnum


class SearchPublicMarketplaceSort(StrEnum):
    NEWEST = "newest"
    PRICE = "price"
    RATING = "rating"
    SALES = "sales"
    VALUE_2 = "-price"

    def __str__(self) -> str:
        return str(self.value)
