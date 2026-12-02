from enum import StrEnum


class WalletUpcomingChargesChargesItemBalance(StrEnum):
    WALLET = "wallet"
    ZINN_CREDIT = "zinn_credit"

    def __str__(self) -> str:
        return str(self.value)
