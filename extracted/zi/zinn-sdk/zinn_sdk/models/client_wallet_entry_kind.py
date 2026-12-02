from enum import StrEnum


class ClientWalletEntryKind(StrEnum):
    ADJUSTMENT = "adjustment"
    CORRECTION = "correction"
    REFUND = "refund"
    REFUND_OUT = "refund_out"
    SPEND = "spend"
    SPEND_REVERSAL = "spend_reversal"
    TOPUP = "topup"

    def __str__(self) -> str:
        return str(self.value)
