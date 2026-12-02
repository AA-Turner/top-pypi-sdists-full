from enum import StrEnum


class ExportAdsAnalyticsTableCompare(StrEnum):
    NONE = "none"
    PREVIOUS = "previous"
    YEAR = "year"

    def __str__(self) -> str:
        return str(self.value)
