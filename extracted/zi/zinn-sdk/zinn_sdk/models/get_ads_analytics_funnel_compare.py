from enum import StrEnum


class GetAdsAnalyticsFunnelCompare(StrEnum):
    NONE = "none"
    PREVIOUS = "previous"
    YEAR = "year"

    def __str__(self) -> str:
        return str(self.value)
