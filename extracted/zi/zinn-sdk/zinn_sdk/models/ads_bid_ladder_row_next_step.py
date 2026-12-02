from enum import StrEnum


class AdsBidLadderRowNextStep(StrEnum):
    CLICKS = "clicks"
    CONVERSIONS = "conversions"
    IMPRESSION_SHARE = "impression_share"
    TARGET_CPA = "target_cpa"
    TARGET_ROAS = "target_roas"
    VALUE_5 = ""

    def __str__(self) -> str:
        return str(self.value)
