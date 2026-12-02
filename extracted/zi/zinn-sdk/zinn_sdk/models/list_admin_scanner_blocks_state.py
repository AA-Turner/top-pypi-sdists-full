from enum import StrEnum


class ListAdminScannerBlocksState(StrEnum):
    ACTIVE = "active"

    def __str__(self) -> str:
        return str(self.value)
