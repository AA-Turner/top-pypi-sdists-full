from enum import StrEnum


class PublisherApplicationState(StrEnum):
    APPROVED = "approved"
    AWAITING_PROOF = "awaiting_proof"
    IN_REVIEW = "in_review"
    REJECTED = "rejected"

    def __str__(self) -> str:
        return str(self.value)
