from enum import StrEnum


class SiteDatabaseExportReadyStatus(StrEnum):
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
