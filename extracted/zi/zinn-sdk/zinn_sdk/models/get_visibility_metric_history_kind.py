from enum import StrEnum


class GetVisibilityMetricHistoryKind(StrEnum):
    BACKLINKS = "backlinks"
    BRAND_MENTIONS = "brand_mentions"
    DOMAIN_SCORE = "domain_score"

    def __str__(self) -> str:
        return str(self.value)
