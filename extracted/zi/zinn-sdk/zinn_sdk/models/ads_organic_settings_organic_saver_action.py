from enum import StrEnum


class AdsOrganicSettingsOrganicSaverAction(StrEnum):
    LOWER = "lower"
    PAUSE = "pause"

    def __str__(self) -> str:
        return str(self.value)
