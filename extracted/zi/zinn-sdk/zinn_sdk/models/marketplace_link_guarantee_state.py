from enum import StrEnum


class MarketplaceLinkGuaranteeState(StrEnum):
    CLOSED_NO_CREDIT_DUE = "closed_no_credit_due"
    CREDITED = "credited"
    EXPIRED = "expired"
    FAILING = "failing"
    LIVE = "live"
    PENDING = "pending"
    REPLACEMENT_DUE = "replacement_due"

    def __str__(self) -> str:
        return str(self.value)
