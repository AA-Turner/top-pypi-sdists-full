from enum import StrEnum


class SiteSeoSettingsFunding(StrEnum):
    NONE = "none"
    OWN_KEY = "own_key"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
