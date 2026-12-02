from enum import StrEnum


class ComputeAddonPurchaseKind(StrEnum):
    BACKUP = "backup"
    CPANEL = "cpanel"
    DISK = "disk"
    IMAGE = "image"
    TIMELINE = "timeline"

    def __str__(self) -> str:
        return str(self.value)
