from enum import StrEnum


class PaymentMethodRemovalBlockedBy(StrEnum):
    ADHOC_CHARGE = "adhoc_charge"
    RESELLER_PROGRAMME = "reseller_programme"
    SUBSCRIPTION = "subscription"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
