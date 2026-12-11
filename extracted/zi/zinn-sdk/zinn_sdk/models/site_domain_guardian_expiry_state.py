from enum import StrEnum


class SiteDomainGuardianExpiryState(StrEnum):
    CANNOT_CHECK = "cannot_check"
    EXPIRED = "expired"
    EXPIRING = "expiring"
    HEALTHY = "healthy"
    NOT_APPLICABLE = "not_applicable"
    NOT_CHECKED = "not_checked"

    def __str__(self) -> str:
        return str(self.value)
