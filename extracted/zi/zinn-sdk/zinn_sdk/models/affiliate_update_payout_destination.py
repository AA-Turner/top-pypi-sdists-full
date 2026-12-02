from enum import StrEnum


class AffiliateUpdatePayoutDestination(StrEnum):
    CASH = "cash"
    WALLET = "wallet"

    def __str__(self) -> str:
        return str(self.value)
