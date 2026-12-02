from enum import StrEnum


class SubscriptionTermSwitchOfferReason(StrEnum):
    BILLING_RAIL = "billing_rail"
    FREE = "free"
    NOT_MONTHLY = "not_monthly"
    NO_PRICE = "no_price"
    RENEWAL_UNPAID = "renewal_unpaid"
    SUBSCRIPTION_NOT_LIVE = "subscription_not_live"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
