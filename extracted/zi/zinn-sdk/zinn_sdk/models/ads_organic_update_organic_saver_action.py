from enum import StrEnum


class AdsOrganicUpdateOrganicSaverAction(StrEnum):
    LOWER = "lower"
    PAUSE = "pause"

    def __str__(self) -> str:
        return str(self.value)
