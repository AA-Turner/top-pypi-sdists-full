from enum import StrEnum


class BillingProfileVatStatus(StrEnum):
    INVALID = "invalid"
    PENDING = "pending"
    UNVALIDATED = "unvalidated"
    VALID = "valid"

    def __str__(self) -> str:
        return str(self.value)
