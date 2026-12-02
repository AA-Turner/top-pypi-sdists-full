from enum import StrEnum


class AdsAiMaxCampaignBasis(StrEnum):
    CONVERSIONS = "conversions"
    VALUE = "value"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
