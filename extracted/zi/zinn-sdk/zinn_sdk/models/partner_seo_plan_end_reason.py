from enum import StrEnum


class PartnerSeoPlanEndReason(StrEnum):
    ACCOUNT_CLOSED = "account_closed"
    CHARGEBACK = "chargeback"
    FRAUD = "fraud"
    REFUND = "refund"

    def __str__(self) -> str:
        return str(self.value)
