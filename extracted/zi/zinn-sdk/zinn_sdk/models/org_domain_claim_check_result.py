from enum import StrEnum


class OrgDomainClaimCheckResult(StrEnum):
    HELD = "held"
    NOT_FOUND = "not_found"
    UNANSWERED = "unanswered"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
