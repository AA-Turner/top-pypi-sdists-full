from enum import StrEnum


class TimeCheckoutBillStatus(StrEnum):
    DRAFT = "draft"
    PAID = "paid"
    SENT = "sent"
    VOID = "void"

    def __str__(self) -> str:
        return str(self.value)
