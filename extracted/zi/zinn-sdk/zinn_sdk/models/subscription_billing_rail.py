from enum import StrEnum


class SubscriptionBillingRail(StrEnum):
    ENGINE = "engine"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
