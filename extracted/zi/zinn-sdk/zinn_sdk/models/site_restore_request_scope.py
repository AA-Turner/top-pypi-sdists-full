from enum import StrEnum


class SiteRestoreRequestScope(StrEnum):
    DATABASE = "database"
    EVERYTHING = "everything"
    FILES = "files"
    NETWORK_SITE = "network_site"

    def __str__(self) -> str:
        return str(self.value)
