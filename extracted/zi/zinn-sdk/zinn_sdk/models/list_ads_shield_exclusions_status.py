from enum import StrEnum


class ListAdsShieldExclusionsStatus(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    QUEUED = "queued"
    REJECTED = "rejected"
    REMOVED = "removed"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
