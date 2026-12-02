from enum import StrEnum


class BillingMarketRuleCryptoAutoRenewOffer(StrEnum):
    NOT_OFFERED = "not_offered"
    OFFERED = "offered"

    def __str__(self) -> str:
        return str(self.value)
