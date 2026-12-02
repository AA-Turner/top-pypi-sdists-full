from enum import StrEnum


class SeoClientSummaryPaymentMethod(StrEnum):
    CARD = "card"
    MANUAL = "manual"
    NOWPAYMENTS = "nowpayments"
    OTHER = "other"
    PAYPAL = "paypal"
    SUBSCRIPTION = "subscription"
    WALLET_ADDRESS = "wallet_address"

    def __str__(self) -> str:
        return str(self.value)
