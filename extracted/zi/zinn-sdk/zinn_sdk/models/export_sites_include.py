from enum import StrEnum


class ExportSitesInclude(StrEnum):
    CREDENTIALS = "credentials"

    def __str__(self) -> str:
        return str(self.value)
