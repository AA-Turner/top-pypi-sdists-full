from enum import StrEnum


class AdsShieldExclusionReason(StrEnum):
    JUNK = "junk"
    VALUE_0 = ""
    WASTE = "waste"

    def __str__(self) -> str:
        return str(self.value)
