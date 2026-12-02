from enum import StrEnum


class DowngradeSiteQuotaResourceResource(StrEnum):
    BANDWIDTH = "bandwidth"
    DATABASE = "database"
    DISK = "disk"
    INODES = "inodes"

    def __str__(self) -> str:
        return str(self.value)
