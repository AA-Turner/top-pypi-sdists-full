from enum import StrEnum


class ListAdsNetworksResponse200DataItemCapabilitiesItem(StrEnum):
    AUDIENCES = "audiences"
    BIDS = "bids"
    BUDGETS = "budgets"
    CREATIVES = "creatives"
    KEYWORDS = "keywords"
    NEGATIVES = "negatives"
    PLACEMENTS = "placements"
    SEARCH_TERMS = "search_terms"

    def __str__(self) -> str:
        return str(self.value)
