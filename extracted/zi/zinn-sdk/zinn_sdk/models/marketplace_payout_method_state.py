from enum import StrEnum


class MarketplacePayoutMethodState(StrEnum):
    PENDING_PROOF = "pending_proof"
    PENDING_REVIEW = "pending_review"
    REJECTED = "rejected"
    RETIRED = "retired"
    UNSUPPORTED = "unsupported"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
