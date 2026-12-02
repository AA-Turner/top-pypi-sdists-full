from enum import StrEnum


class AdsFoundRivalSource(StrEnum):
    BRAND_BIDDER = "brand_bidder"
    SEARCH = "search"

    def __str__(self) -> str:
        return str(self.value)
