from enum import StrEnum


class InvoiceVatCheckOutcome(StrEnum):
    INVALID = "invalid"
    VALID = "valid"

    def __str__(self) -> str:
        return str(self.value)
