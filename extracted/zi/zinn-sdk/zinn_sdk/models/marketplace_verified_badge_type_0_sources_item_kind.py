from enum import StrEnum


class MarketplaceVerifiedBadgeType0SourcesItemKind(StrEnum):
    REVENUE = "revenue"
    TRAFFIC = "traffic"

    def __str__(self) -> str:
        return str(self.value)
