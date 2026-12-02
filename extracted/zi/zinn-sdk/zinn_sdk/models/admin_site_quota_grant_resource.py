from enum import StrEnum


class AdminSiteQuotaGrantResource(StrEnum):
    DISK = "disk"
    INODES = "inodes"

    def __str__(self) -> str:
        return str(self.value)
