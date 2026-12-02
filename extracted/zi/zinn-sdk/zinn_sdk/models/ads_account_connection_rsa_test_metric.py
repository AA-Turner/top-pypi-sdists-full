from enum import StrEnum


class AdsAccountConnectionRsaTestMetric(StrEnum):
    CONVERSIONS = "conversions"
    CTR = "ctr"

    def __str__(self) -> str:
        return str(self.value)
