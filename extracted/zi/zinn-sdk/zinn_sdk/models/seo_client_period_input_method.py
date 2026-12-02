from enum import StrEnum


class SeoClientPeriodInputMethod(StrEnum):
    CARD = "card"
    MANUAL = "manual"
    NOWPAYMENTS = "nowpayments"
    OTHER = "other"
    PAYPAL = "paypal"
    WALLET_ADDRESS = "wallet_address"

    def __str__(self) -> str:
        return str(self.value)
