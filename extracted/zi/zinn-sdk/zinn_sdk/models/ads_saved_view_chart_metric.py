from enum import StrEnum


class AdsSavedViewChartMetric(StrEnum):
    CLICKS = "clicks"
    CONVERSIONS = "conversions"
    CONVRATE = "convRate"
    COST = "cost"
    CPA = "cpa"
    CPC = "cpc"
    CTR = "ctr"
    IMPRESSIONS = "impressions"
    ROAS = "roas"
    VALUE = "value"

    def __str__(self) -> str:
        return str(self.value)
