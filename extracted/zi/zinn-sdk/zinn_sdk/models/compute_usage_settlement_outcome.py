from enum import StrEnum


class ComputeUsageSettlementOutcome(StrEnum):
    INSUFFICIENT_FUNDS = "insufficient_funds"
    PAID = "paid"
    UNTAXED = "untaxed"

    def __str__(self) -> str:
        return str(self.value)
