from enum import StrEnum


class MarketplaceVerifiedBadgeType0SourcesItemBy(StrEnum):
    GA4 = "ga4"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
