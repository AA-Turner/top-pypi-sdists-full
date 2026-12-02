from enum import StrEnum


class SiteMigrationFitShortfallType0Unit(StrEnum):
    FILES = "files"
    MB = "MB"

    def __str__(self) -> str:
        return str(self.value)
