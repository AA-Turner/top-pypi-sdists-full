from enum import StrEnum


class WalletSettingsAutoTopupRail(StrEnum):
    CRYPTO = "crypto"
    PAYPAL_SUBSCRIPTION = "paypal_subscription"
    SAVED_METHOD = "saved_method"

    def __str__(self) -> str:
        return str(self.value)
