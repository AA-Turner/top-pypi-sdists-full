from enum import StrEnum


class GetMarketplaceValuationEstimateTrend(StrEnum):
    DECLINING = "declining"
    FLAT = "flat"
    GROWING = "growing"

    def __str__(self) -> str:
        return str(self.value)
