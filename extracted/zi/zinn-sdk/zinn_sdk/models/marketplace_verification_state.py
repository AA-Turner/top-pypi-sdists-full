from enum import StrEnum


class MarketplaceVerificationState(StrEnum):
    APPROVED = "approved"
    DOCUMENTS_REQUESTED = "documents_requested"
    EXPIRED = "expired"
    IN_REVIEW = "in_review"
    NOT_STARTED = "not_started"
    REJECTED = "rejected"
    SUBMITTED = "submitted"

    def __str__(self) -> str:
        return str(self.value)
