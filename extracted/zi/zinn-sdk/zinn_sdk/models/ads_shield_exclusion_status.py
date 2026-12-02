from enum import StrEnum


class AdsShieldExclusionStatus(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    LISTED = "listed"
    QUEUED = "queued"
    REJECTED = "rejected"
    REMOVED = "removed"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
