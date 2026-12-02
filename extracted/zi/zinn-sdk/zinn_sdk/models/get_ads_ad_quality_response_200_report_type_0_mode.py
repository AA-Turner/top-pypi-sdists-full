from enum import StrEnum


class GetAdsAdQualityResponse200ReportType0Mode(StrEnum):
    APPROVE = "approve"
    AUTO = "auto"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)
