from enum import StrEnum


class AdminAiModelCatalogueEntryStatus(StrEnum):
    CURRENT = "current"
    REMOVED = "removed"
    RETIRING = "retiring"

    def __str__(self) -> str:
        return str(self.value)
