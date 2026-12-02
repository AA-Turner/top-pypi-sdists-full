from enum import StrEnum


class DirectInvoiceCreateLinesItemTaxServiceType(StrEnum):
    ADVERTISING_SERVICE = "advertising_service"
    ELECTRONICALLY_SUPPLIED = "electronically_supplied"
    GENERAL_SERVICE = "general_service"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
