from enum import StrEnum


class AgencyInvoiceLineWriteKind(StrEnum):
    HOURLY = "hourly"
    QUANTITY = "quantity"

    def __str__(self) -> str:
        return str(self.value)
