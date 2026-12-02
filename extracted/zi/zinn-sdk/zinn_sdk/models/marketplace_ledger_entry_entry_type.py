from enum import StrEnum


class MarketplaceLedgerEntryEntryType(StrEnum):
    ADJUSTMENT = "adjustment"
    PAYOUT = "payout"
    REVERSAL = "reversal"
    VENDOR_PAYABLE = "vendor_payable"

    def __str__(self) -> str:
        return str(self.value)
