from enum import StrEnum


class SeoDataOverviewSitesItemMetricsItemBetter(StrEnum):
    HIGHER = "higher"
    LOWER = "lower"

    def __str__(self) -> str:
        return str(self.value)
