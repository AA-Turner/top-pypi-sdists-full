from enum import StrEnum


class BillingMarketRuleWriteAutoRenewOffer(StrEnum):
    NOT_OFFERED = "not_offered"
    OFFERED = "offered"

    def __str__(self) -> str:
        return str(self.value)
