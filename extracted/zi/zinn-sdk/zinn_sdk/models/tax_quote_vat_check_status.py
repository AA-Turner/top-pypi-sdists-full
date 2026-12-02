from enum import StrEnum


class TaxQuoteVatCheckStatus(StrEnum):
    CONFIRMED = "confirmed"
    NOT_CHECKABLE = "not_checkable"
    NOT_CONFIRMED = "not_confirmed"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
