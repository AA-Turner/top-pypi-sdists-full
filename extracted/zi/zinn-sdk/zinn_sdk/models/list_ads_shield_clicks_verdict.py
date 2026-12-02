from enum import StrEnum


class ListAdsShieldClicksVerdict(StrEnum):
    CLEAN = "clean"
    CONVERTED = "converted"
    SUSPECTED = "suspected"

    def __str__(self) -> str:
        return str(self.value)
