from enum import StrEnum


class VendorSpendBasis(StrEnum):
    ESTIMATE = "estimate"
    VALUE_2 = ""
    VENDOR = "vendor"

    def __str__(self) -> str:
        return str(self.value)
