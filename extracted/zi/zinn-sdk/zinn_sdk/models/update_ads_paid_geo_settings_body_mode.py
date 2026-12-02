from enum import StrEnum


class UpdateAdsPaidGeoSettingsBodyMode(StrEnum):
    AUTO = "auto"
    OFF = "off"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
