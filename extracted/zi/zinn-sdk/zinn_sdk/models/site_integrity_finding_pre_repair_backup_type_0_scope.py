from enum import StrEnum


class SiteIntegrityFindingPreRepairBackupType0Scope(StrEnum):
    CORE = "core"
    DB = "db"

    def __str__(self) -> str:
        return str(self.value)
