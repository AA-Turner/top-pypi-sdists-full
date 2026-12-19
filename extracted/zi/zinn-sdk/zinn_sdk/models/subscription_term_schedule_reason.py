from enum import StrEnum


class SubscriptionTermScheduleReason(StrEnum):
    FREE = "free"
    NOT_RENEWING = "not_renewing"
    NOT_YEARLY = "not_yearly"
    NO_PRICE = "no_price"
    RENEWAL_STARTED = "renewal_started"
    RENEWAL_UNPAID = "renewal_unpaid"
    SUBSCRIPTION_NOT_LIVE = "subscription_not_live"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
