from enum import StrEnum


class OrphanPaymentProvider(StrEnum):
    NOWPAYMENTS = "nowpayments"
    PAYPAL = "paypal"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
