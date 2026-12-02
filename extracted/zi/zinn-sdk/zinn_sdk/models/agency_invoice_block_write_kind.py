from enum import StrEnum


class AgencyInvoiceBlockWriteKind(StrEnum):
    FOOTER = "footer"
    NOTES = "notes"
    TERMS = "terms"

    def __str__(self) -> str:
        return str(self.value)
