from enum import StrEnum


class SiteSmartUpdateRunItemsItemKind(StrEnum):
    PHP = "php"
    PLUGIN = "plugin"
    THEME = "theme"

    def __str__(self) -> str:
        return str(self.value)
