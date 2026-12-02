from enum import StrEnum


class MigrationSourceInventorySitesItemKind(StrEnum):
    ADDON = "addon"
    MAIN = "main"
    SUBDOMAIN = "subdomain"

    def __str__(self) -> str:
        return str(self.value)
