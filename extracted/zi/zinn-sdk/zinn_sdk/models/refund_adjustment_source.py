from enum import StrEnum


class RefundAdjustmentSource(StrEnum):
    PAYPAL_WEBHOOK = "paypal-webhook"
    PLATFORM = "platform"
    STRIPE_WEBHOOK = "stripe-webhook"

    def __str__(self) -> str:
        return str(self.value)
