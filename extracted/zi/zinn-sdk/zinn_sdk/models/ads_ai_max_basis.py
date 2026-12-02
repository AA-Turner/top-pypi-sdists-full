from enum import StrEnum


class AdsAiMaxBasis(StrEnum):
    CONVERSIONS = "conversions"
    VALUE = "value"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
