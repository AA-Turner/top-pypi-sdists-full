from enum import StrEnum


class PartnerCapabilitiesDomainOrdersStatement(StrEnum):
    INTERNAL = "internal"
    INVOICE = "invoice"

    def __str__(self) -> str:
        return str(self.value)
