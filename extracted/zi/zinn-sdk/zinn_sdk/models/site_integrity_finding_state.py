from enum import StrEnum


class SiteIntegrityFindingState(StrEnum):
    DISMISSED = "dismissed"
    GONE = "gone"
    REPAIRED = "repaired"
    REPAIR_FAILED = "repair_failed"
    REPORTED = "reported"

    def __str__(self) -> str:
        return str(self.value)
