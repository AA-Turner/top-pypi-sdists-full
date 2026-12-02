from enum import StrEnum


class PartnerCapabilitiesHostingOrdersResourceBoostsRemoval(StrEnum):
    END_OF_PAID_MONTH = "end_of_paid_month"

    def __str__(self) -> str:
        return str(self.value)
