from enum import StrEnum


class SeoSearchAnalyticsQueryDimensionsItem(StrEnum):
    COUNTRY = "country"
    DATE = "date"
    DEVICE = "device"
    HOUR = "hour"
    PAGE = "page"
    QUERY = "query"
    SEARCHAPPEARANCE = "searchAppearance"

    def __str__(self) -> str:
        return str(self.value)
