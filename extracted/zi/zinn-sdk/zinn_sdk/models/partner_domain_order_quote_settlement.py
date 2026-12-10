from enum import StrEnum


class PartnerDomainOrderQuoteSettlement(StrEnum):
    CUSTOMER = "customer"
    PARTNER = "partner"

    def __str__(self) -> str:
        return str(self.value)
