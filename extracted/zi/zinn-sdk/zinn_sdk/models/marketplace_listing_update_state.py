from enum import StrEnum


class MarketplaceListingUpdateState(StrEnum):
    ARCHIVED = "archived"
    LIVE = "live"
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
