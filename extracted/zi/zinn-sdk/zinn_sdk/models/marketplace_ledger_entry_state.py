from enum import StrEnum


class MarketplaceLedgerEntryState(StrEnum):
    PAID = "paid"
    PENDING = "pending"
    RELEASED = "released"
    REVERSED = "reversed"

    def __str__(self) -> str:
        return str(self.value)
