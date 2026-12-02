from enum import StrEnum


class AdsOrganicSettingsOrganicSaverMode(StrEnum):
    OFF = "off"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
