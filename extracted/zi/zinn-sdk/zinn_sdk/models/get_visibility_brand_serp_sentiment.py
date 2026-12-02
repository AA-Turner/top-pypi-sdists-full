from enum import StrEnum


class GetVisibilityBrandSerpSentiment(StrEnum):
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    UNCLASSIFIED = "unclassified"

    def __str__(self) -> str:
        return str(self.value)
