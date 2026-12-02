from enum import StrEnum


class AffiliateCommissionSettleAction(StrEnum):
    APPROVE = "approve"
    PAY = "pay"
    REVERSE = "reverse"

    def __str__(self) -> str:
        return str(self.value)
