from enum import StrEnum


class AgencyInvoiceBlockKind(StrEnum):
    FOOTER = "footer"
    NOTES = "notes"
    TERMS = "terms"

    def __str__(self) -> str:
        return str(self.value)
