from enum import StrEnum


class AgencyInvoiceStatus(StrEnum):
    DRAFT = "draft"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    SENT = "sent"
    VOID = "void"

    def __str__(self) -> str:
        return str(self.value)
