from enum import StrEnum


class VendorState(StrEnum):
    APPROVED = "approved"
    CLOSED = "closed"
    DETAILS_SUBMITTED = "details_submitted"
    REGISTERED = "registered"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    UNDER_REVIEW = "under_review"

    def __str__(self) -> str:
        return str(self.value)
