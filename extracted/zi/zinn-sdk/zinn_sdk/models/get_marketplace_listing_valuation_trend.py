from enum import StrEnum


class GetMarketplaceListingValuationTrend(StrEnum):
    DECLINING = "declining"
    FLAT = "flat"
    GROWING = "growing"

    def __str__(self) -> str:
        return str(self.value)
