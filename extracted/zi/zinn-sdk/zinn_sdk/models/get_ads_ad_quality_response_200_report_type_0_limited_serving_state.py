from enum import StrEnum


class GetAdsAdQualityResponse200ReportType0LimitedServingState(StrEnum):
    ATRISK = "atRisk"
    CLEAR = "clear"
    LIMITED = "limited"

    def __str__(self) -> str:
        return str(self.value)
