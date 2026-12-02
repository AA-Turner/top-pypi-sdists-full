from enum import StrEnum


class OrphanPaymentKind(StrEnum):
    CLOSED_ORG = "closed_org"
    PAYMENT = "payment"
    PROVIDER_SUBSCRIPTION = "provider_subscription"
    SUBSCRIPTION_CHARGE = "subscription_charge"
    SURPLUS = "surplus"
    UNMATCHED = "unmatched"

    def __str__(self) -> str:
        return str(self.value)
