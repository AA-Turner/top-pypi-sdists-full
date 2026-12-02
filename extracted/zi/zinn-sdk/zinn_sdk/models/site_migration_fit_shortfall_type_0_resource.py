from enum import StrEnum


class SiteMigrationFitShortfallType0Resource(StrEnum):
    DISK = "disk"
    INODES = "inodes"

    def __str__(self) -> str:
        return str(self.value)
