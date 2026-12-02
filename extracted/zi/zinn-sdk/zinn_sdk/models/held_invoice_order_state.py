from enum import StrEnum


class HeldInvoiceOrderState(StrEnum):
    AWAITING_CUSTOMER = "awaiting_customer"
    EXCLUDED = "excluded"
    ISSUED = "issued"
    ISSUING = "issuing"
    UNDECIDED = "undecided"

    def __str__(self) -> str:
        return str(self.value)
