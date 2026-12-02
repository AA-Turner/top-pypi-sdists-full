from enum import StrEnum


class UnbilledTimeBillingTarget(StrEnum):
    AGENCY_INVOICING = "agency_invoicing"
    PLATFORM_CHECKOUT = "platform_checkout"

    def __str__(self) -> str:
        return str(self.value)
