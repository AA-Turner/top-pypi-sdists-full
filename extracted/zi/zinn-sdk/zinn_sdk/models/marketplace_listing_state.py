from enum import StrEnum


class MarketplaceListingState(StrEnum):
    ARCHIVED = "archived"
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    LIVE = "live"
    PAUSED = "paused"
    REJECTED = "rejected"

    def __str__(self) -> str:
        return str(self.value)
