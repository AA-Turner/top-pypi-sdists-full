from enum import StrEnum


class BillingMarketRuleWritePaypalAutoRenewOffer(StrEnum):
    NOT_OFFERED = "not_offered"
    OFFERED = "offered"

    def __str__(self) -> str:
        return str(self.value)
