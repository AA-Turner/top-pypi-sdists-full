from enum import StrEnum


class AdsConnectionSettingsUpdateCountryWasteMode(StrEnum):
    AUTO = "auto"
    OFF = "off"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
