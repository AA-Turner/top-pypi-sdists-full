from enum import StrEnum


class PartnerPaymentRailsItem(StrEnum):
    CARD = "card"

    def __str__(self) -> str:
        return str(self.value)
