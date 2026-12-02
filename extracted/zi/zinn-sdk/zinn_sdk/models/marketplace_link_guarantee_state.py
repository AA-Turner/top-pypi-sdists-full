from enum import StrEnum


class MarketplaceLinkGuaranteeState(StrEnum):
    CREDITED = "credited"
    EXPIRED = "expired"
    FAILING = "failing"
    LIVE = "live"
    PENDING = "pending"
    REPLACEMENT_DUE = "replacement_due"

    def __str__(self) -> str:
        return str(self.value)
