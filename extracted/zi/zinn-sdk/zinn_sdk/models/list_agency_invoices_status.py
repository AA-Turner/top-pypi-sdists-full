from enum import StrEnum


class ListAgencyInvoicesStatus(StrEnum):
    DRAFT = "draft"
    OVERDUE = "overdue"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    SENT = "sent"
    VOID = "void"

    def __str__(self) -> str:
        return str(self.value)
