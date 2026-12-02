from enum import StrEnum


class WalletSettingsUpdateAutoTopupRail(StrEnum):
    CRYPTO = "crypto"
    SAVED_METHOD = "saved_method"

    def __str__(self) -> str:
        return str(self.value)
