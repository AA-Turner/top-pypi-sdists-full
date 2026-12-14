from enum import StrEnum


class PartnerSeoOrderDisputeCreditType1Statement(StrEnum):
    INTERNAL = "internal"
    INVOICE = "invoice"

    def __str__(self) -> str:
        return str(self.value)
