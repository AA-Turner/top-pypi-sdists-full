from enum import StrEnum


class AffiliateSalesPageSalesItemTakenBackReason(StrEnum):
    BANK_REVERSED = "bank_reversed"
    PARTLY_REFUNDED = "partly_refunded"
    REFUNDED = "refunded"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
