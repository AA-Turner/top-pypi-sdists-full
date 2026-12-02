from enum import StrEnum


class MarketplaceBillingMode(StrEnum):
    ONE_TIME = "one_time"
    SUBSCRIPTION = "subscription"

    def __str__(self) -> str:
        return str(self.value)
