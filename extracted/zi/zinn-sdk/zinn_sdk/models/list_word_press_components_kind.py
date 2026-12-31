from enum import StrEnum


class ListWordPressComponentsKind(StrEnum):
    PLUGIN = "plugin"
    THEME = "theme"

    def __str__(self) -> str:
        return str(self.value)
