from enum import StrEnum


class ExportAdsAnalyticsTableTable(StrEnum):
    BREAKDOWN = "breakdown"
    CURRENCIES = "currencies"
    IMPACT_CHANGES = "impact_changes"
    IMPACT_FRAUD = "impact_fraud"
    IMPACT_REFUNDS = "impact_refunds"
    IMPACT_WASTE = "impact_waste"
    TRUTH = "truth"

    def __str__(self) -> str:
        return str(self.value)
