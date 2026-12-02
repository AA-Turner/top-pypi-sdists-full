from enum import StrEnum


class AdsRsaTestMetric(StrEnum):
    CONVERSIONS = "conversions"
    CTR = "ctr"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
