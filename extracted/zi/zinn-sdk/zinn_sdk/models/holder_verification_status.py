from enum import StrEnum


class HolderVerificationStatus(StrEnum):
    AWAITING_DOCUMENTS = "awaiting_documents"
    CANCELLED = "cancelled"
    CHANGES_REQUESTED = "changes_requested"
    EXPIRED = "expired"
    PENDING_CONFIRMATION = "pending_confirmation"
    SUBMITTED_TO_REGISTRAR = "submitted_to_registrar"
    UNDER_REVIEW = "under_review"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
