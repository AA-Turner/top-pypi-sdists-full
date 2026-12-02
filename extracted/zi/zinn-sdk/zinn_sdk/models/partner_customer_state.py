from enum import StrEnum


class PartnerCustomerState(StrEnum):
    ACTIVE = "active"
    PENDING_CONSENT = "pending_consent"
    REVOKED = "revoked"

    def __str__(self) -> str:
        return str(self.value)
