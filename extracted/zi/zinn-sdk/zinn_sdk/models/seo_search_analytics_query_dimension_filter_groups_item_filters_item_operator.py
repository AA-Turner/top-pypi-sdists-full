from enum import StrEnum


class SeoSearchAnalyticsQueryDimensionFilterGroupsItemFiltersItemOperator(StrEnum):
    CONTAINS = "contains"
    EQUALS = "equals"
    EXCLUDINGREGEX = "excludingRegex"
    INCLUDINGREGEX = "includingRegex"
    NOTCONTAINS = "notContains"
    NOTEQUALS = "notEquals"

    def __str__(self) -> str:
        return str(self.value)
