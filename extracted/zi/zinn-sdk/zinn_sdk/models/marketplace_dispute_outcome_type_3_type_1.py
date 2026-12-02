from enum import StrEnum


class MarketplaceDisputeOutcomeType3Type1(StrEnum):
    REFUND_CREDIT = "refund_credit"
    REFUND_MANUAL_REQUIRED = "refund_manual_required"
    RELEASE = "release"

    def __str__(self) -> str:
        return str(self.value)
