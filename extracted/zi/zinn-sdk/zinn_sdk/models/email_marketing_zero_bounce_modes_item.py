from enum import StrEnum


class EmailMarketingZeroBounceModesItem(StrEnum):
    INVALID = "invalid"
    OFF = "off"
    RISKY = "risky"

    def __str__(self) -> str:
        return str(self.value)
