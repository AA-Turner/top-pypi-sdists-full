from enum import StrEnum


class HeldInvoiceResolveRequestTreatment(StrEnum):
    ABSORB_VAT = "absorb_vat"
    EXCLUDE_INTERNAL = "exclude_internal"
    NEED_COUNTRY = "need_country"
    ZERO_RATE = "zero_rate"

    def __str__(self) -> str:
        return str(self.value)
