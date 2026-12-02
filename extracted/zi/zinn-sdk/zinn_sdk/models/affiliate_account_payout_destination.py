from enum import StrEnum


class AffiliateAccountPayoutDestination(StrEnum):
    CASH = "cash"
    WALLET = "wallet"

    def __str__(self) -> str:
        return str(self.value)
