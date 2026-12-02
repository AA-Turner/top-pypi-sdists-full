from enum import StrEnum


class SeoSearchAnalyticsQueryAggregationType(StrEnum):
    AUTO = "auto"
    BYPAGE = "byPage"
    BYPROPERTY = "byProperty"

    def __str__(self) -> str:
        return str(self.value)
