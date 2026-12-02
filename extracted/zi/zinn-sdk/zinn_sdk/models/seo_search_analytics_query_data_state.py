from enum import StrEnum


class SeoSearchAnalyticsQueryDataState(StrEnum):
    ALL = "all"
    FINAL = "final"
    HOURLY_ALL = "hourly_all"

    def __str__(self) -> str:
        return str(self.value)
