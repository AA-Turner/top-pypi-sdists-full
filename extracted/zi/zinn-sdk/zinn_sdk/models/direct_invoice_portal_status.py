from enum import StrEnum


class DirectInvoicePortalStatus(StrEnum):
    PAID = "paid"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
