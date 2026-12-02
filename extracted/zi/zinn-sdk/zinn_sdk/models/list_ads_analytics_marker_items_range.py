from enum import StrEnum


class ListAdsAnalyticsMarkerItemsRange(StrEnum):
    CUSTOM = "custom"
    VALUE_0 = "7d"
    VALUE_1 = "30d"
    VALUE_2 = "90d"
    VALUE_4 = "12m"
    YTD = "ytd"

    def __str__(self) -> str:
        return str(self.value)
