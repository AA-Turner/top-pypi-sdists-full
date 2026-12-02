from enum import StrEnum


class AdsRuleCatalogueMetricsItemUnit(StrEnum):
    BASIS_POINTS = "basis_points"
    COUNT = "count"
    MONEY_MINOR = "money_minor"
    PERCENT = "percent"

    def __str__(self) -> str:
        return str(self.value)
