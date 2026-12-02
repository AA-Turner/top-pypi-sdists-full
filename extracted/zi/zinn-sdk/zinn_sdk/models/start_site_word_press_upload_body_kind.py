from enum import StrEnum


class StartSiteWordPressUploadBodyKind(StrEnum):
    PLUGIN = "plugin"
    THEME = "theme"

    def __str__(self) -> str:
        return str(self.value)
