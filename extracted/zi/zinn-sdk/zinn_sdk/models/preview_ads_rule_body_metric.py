from enum import StrEnum


class PreviewAdsRuleBodyMetric(StrEnum):
    CLICKS = "clicks"
    CONVERSIONS = "conversions"
    CONVERSION_RATE = "conversion_rate"
    COST = "cost"
    COST_WITHOUT_CONVERSIONS = "cost_without_conversions"
    CPA = "cpa"
    CTR = "ctr"
    IMPRESSIONS = "impressions"
    ROAS = "roas"

    def __str__(self) -> str:
        return str(self.value)
