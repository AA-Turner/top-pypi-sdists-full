from enum import StrEnum


class GetAdsAnalyticsBreakdownCompare(StrEnum):
    NONE = "none"
    PREVIOUS = "previous"
    YEAR = "year"

    def __str__(self) -> str:
        return str(self.value)
