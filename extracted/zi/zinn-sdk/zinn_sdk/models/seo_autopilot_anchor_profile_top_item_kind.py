from enum import StrEnum


class SeoAutopilotAnchorProfileTopItemKind(StrEnum):
    BRANDED = "branded"
    KEYWORD = "keyword"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)
