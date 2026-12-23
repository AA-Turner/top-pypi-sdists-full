from enum import StrEnum


class AffiliatePayoutMethodRail(StrEnum):
    BANK = "bank"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
