from enum import StrEnum


class AdsClientPortalChangeStatus(StrEnum):
    APPLIED = "applied"
    APPROVED = "approved"
    FAILED = "failed"
    PENDING = "pending"
    REFUSED = "refused"
    REJECTED = "rejected"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
