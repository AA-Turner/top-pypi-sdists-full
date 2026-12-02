from enum import StrEnum


class BillingMarketRuleAutoRenewOffer(StrEnum):
    NOT_OFFERED = "not_offered"
    OFFERED = "offered"

    def __str__(self) -> str:
        return str(self.value)
