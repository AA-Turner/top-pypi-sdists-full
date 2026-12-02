from enum import StrEnum


class AdsBrandBidderSource(StrEnum):
    AUCTIONINSIGHTS = "auctionInsights"
    BRANDPOSITION = "brandPosition"

    def __str__(self) -> str:
        return str(self.value)
