from enum import StrEnum


class AffiliateAccountKycState(StrEnum):
    NOT_REQUIRED = "not_required"
    REJECTED = "rejected"
    REQUIRED = "required"
    SUBMITTED = "submitted"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
