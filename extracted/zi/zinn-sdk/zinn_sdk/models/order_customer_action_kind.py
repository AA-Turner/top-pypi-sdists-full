from enum import StrEnum


class OrderCustomerActionKind(StrEnum):
    APPROVE = "approve"
    AUTHENTICATE = "authenticate"
    PAY = "pay"

    def __str__(self) -> str:
        return str(self.value)
