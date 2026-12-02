from enum import StrEnum


class AdsAnalyticsFunnelStepStep(StrEnum):
    CLICKS = "clicks"
    CONVERSIONS = "conversions"
    IMPRESSIONS = "impressions"
    PAID = "paid"

    def __str__(self) -> str:
        return str(self.value)
