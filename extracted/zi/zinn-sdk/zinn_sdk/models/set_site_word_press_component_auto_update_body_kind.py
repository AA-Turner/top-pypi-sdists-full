from enum import StrEnum


class SetSiteWordPressComponentAutoUpdateBodyKind(StrEnum):
    PLUGIN = "plugin"
    THEME = "theme"

    def __str__(self) -> str:
        return str(self.value)
