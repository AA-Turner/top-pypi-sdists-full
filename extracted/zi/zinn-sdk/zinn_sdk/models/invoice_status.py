from enum import StrEnum


class InvoiceStatus(StrEnum):
    CREDITED = "credited"
    DUE = "due"
    OVERDUE = "overdue"
    PAID = "paid"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
