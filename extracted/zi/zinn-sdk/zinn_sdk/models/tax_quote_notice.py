from enum import StrEnum


class TaxQuoteNotice(StrEnum):
    NO_VAT = "no_vat"
    REVERSE_CHARGE = "reverse_charge"
    VAT_AT_CHECKOUT = "vat_at_checkout"
    VAT_INCLUDED = "vat_included"

    def __str__(self) -> str:
        return str(self.value)
