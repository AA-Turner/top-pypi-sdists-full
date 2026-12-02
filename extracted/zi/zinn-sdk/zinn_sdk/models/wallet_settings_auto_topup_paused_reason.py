from enum import StrEnum


class WalletSettingsAutoTopupPausedReason(StrEnum):
    CRYPTO_USD_ONLY = "crypto_usd_only"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
