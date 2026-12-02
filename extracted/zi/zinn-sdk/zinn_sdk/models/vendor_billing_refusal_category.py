from enum import StrEnum


class VendorBillingRefusalCategory(StrEnum):
    PREFLIGHT = "preflight"
    VENDOR_REFUSED = "vendor_refused"

    def __str__(self) -> str:
        return str(self.value)
