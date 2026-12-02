from enum import IntEnum


class GetAdsReportPdfDays(IntEnum):
    VALUE_7 = 7
    VALUE_30 = 30
    VALUE_90 = 90

    def __str__(self) -> str:
        return str(self.value)
