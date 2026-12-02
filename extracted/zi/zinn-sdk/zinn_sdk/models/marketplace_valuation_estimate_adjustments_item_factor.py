from enum import StrEnum


class MarketplaceValuationEstimateAdjustmentsItemFactor(StrEnum):
    AGE = "age"
    CONCENTRATION = "concentration"
    TREND = "trend"
    VERIFICATION = "verification"

    def __str__(self) -> str:
        return str(self.value)
