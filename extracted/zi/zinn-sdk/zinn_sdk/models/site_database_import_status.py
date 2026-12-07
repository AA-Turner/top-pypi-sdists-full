from enum import StrEnum


class SiteDatabaseImportStatus(StrEnum):
    ASSEMBLING = "assembling"
    FAILED = "failed"
    INSTALLED = "installed"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
