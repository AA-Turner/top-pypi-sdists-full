from enum import StrEnum


class OrderCardPaymentStartIntentKind(StrEnum):
    PAYMENT = "payment"

    def __str__(self) -> str:
        return str(self.value)
