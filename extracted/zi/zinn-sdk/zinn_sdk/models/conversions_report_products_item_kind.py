from enum import StrEnum


class ConversionsReportProductsItemKind(StrEnum):
    BUNDLE = "bundle"
    PLUGIN = "plugin"
    THEME = "theme"

    def __str__(self) -> str:
        return str(self.value)
