from enum import StrEnum


class GetAdsAnalyticsImpactCompare(StrEnum):
    NONE = "none"
    PREVIOUS = "previous"
    YEAR = "year"

    def __str__(self) -> str:
        return str(self.value)
