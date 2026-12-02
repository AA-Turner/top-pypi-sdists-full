from enum import StrEnum


class SiteCleanerJobKind(StrEnum):
    CLEAN = "clean"
    SCAN = "scan"
    UNDO = "undo"

    def __str__(self) -> str:
        return str(self.value)
