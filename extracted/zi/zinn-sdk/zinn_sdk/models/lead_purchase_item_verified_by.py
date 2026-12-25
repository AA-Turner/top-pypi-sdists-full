from enum import StrEnum


class LeadPurchaseItemVerifiedBy(StrEnum):
    SECOND_CHECK = "second_check"
    SUPPLIER = "supplier"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
