from enum import StrEnum


class DomainVettingLedgerItemKind(StrEnum):
    ADJUST = "adjust"
    PURCHASE = "purchase"
    REFUND = "refund"
    USE = "use"

    def __str__(self) -> str:
        return str(self.value)
