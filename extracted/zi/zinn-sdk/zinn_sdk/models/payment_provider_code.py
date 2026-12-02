from enum import StrEnum


class PaymentProviderCode(StrEnum):
    NOWPAYMENTS = "nowpayments"
    PAYPAL = "paypal"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
