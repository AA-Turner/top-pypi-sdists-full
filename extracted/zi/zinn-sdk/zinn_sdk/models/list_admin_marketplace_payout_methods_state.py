from enum import StrEnum


class ListAdminMarketplacePayoutMethodsState(StrEnum):
    ALL = "all"
    PENDING_PROOF = "pending_proof"
    PENDING_REVIEW = "pending_review"
    REJECTED = "rejected"
    RETIRED = "retired"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
