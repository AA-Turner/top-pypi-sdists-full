from enum import StrEnum


class AdsConnectionSettingsUpdateTidyPausedMode(StrEnum):
    AUTO = "auto"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
