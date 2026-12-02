from enum import StrEnum


class AgencyInvoiceCheckoutActionKind(StrEnum):
    ADD_PAYMENT_METHOD = "add_payment_method"
    APPROVE = "approve"
    AUTHENTICATE = "authenticate"
    PAY = "pay"

    def __str__(self) -> str:
        return str(self.value)
