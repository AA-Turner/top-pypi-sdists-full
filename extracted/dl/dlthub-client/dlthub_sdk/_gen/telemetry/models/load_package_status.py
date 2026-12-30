# Python internals
from enum import StrEnum


class LoadPackageStatus(StrEnum):
    ABORTED = "aborted"
    EXTRACTED = "extracted"
    LOADED = "loaded"
    NEW = "new"
    NORMALIZED = "normalized"

    def __str__(self) -> str:
        return str(self.value)
