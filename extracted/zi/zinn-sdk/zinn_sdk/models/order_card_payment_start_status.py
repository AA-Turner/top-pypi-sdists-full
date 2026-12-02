from enum import StrEnum


class OrderCardPaymentStartStatus(StrEnum):
    COVERED_BY_CREDIT = "covered_by_credit"
    REQUIRES_PAYMENT = "requires_payment"

    def __str__(self) -> str:
        return str(self.value)
