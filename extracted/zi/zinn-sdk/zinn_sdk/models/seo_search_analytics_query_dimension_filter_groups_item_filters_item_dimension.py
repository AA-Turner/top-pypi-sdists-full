from enum import StrEnum


class SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemDimension(StrEnum):
    COUNTRY = "country"
    DEVICE = "device"
    PAGE = "page"
    QUERY = "query"
    SEARCHAPPEARANCE = "searchAppearance"

    def __str__(self) -> str:
        return str(self.value)
