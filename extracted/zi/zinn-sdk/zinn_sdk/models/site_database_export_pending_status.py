from enum import StrEnum


class SiteDatabaseExportPendingStatus(StrEnum):
    PREPARING = "preparing"

    def __str__(self) -> str:
        return str(self.value)
