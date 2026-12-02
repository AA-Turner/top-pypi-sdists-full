from enum import StrEnum


class AdsGeoHoldoutVerdict(StrEnum):
    INCONCLUSIVE = "inconclusive"
    LIFT = "lift"
    NOLIFT = "noLift"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
