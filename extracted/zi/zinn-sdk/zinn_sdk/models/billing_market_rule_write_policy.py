from enum import StrEnum


class BillingMarketRuleWritePolicy(StrEnum):
    AUTOMATIC = "automatic"
    MANUAL_ONLY = "manual_only"
    REQUIRES_MANDATE_REGISTRATION = "requires_mandate_registration"

    def __str__(self) -> str:
        return str(self.value)
