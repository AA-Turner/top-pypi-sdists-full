from enum import StrEnum


class AffiliateBalancesPayoutDestination(StrEnum):
    CASH = "cash"
    WALLET = "wallet"

    def __str__(self) -> str:
        return str(self.value)
