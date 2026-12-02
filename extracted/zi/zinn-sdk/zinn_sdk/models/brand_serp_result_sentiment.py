from enum import StrEnum


class BrandSerpResultSentiment(StrEnum):
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    UNCLASSIFIED = "unclassified"

    def __str__(self) -> str:
        return str(self.value)
