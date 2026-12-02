from enum import StrEnum


class SiteApplicationReinstallMode(StrEnum):
    FRESH = "fresh"
    KEEP_DATABASE = "keep_database"

    def __str__(self) -> str:
        return str(self.value)
