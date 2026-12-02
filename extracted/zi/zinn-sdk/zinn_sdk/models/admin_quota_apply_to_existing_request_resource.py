from enum import StrEnum


class AdminQuotaApplyToExistingRequestResource(StrEnum):
    DISK = "disk"
    INODES = "inodes"

    def __str__(self) -> str:
        return str(self.value)
