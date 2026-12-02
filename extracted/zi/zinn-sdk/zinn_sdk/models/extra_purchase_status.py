from enum import StrEnum


class ExtraPurchaseStatus(StrEnum):
    AWAITING_PAYMENT = "awaiting_payment"
    AWAITING_STAFF = "awaiting_staff"
    COMPLETED = "completed"
    FAILED = "failed"
    FULFILLING = "fulfilling"
    PENDING = "pending"
    REFUNDED = "refunded"
    SUPERSEDED = "superseded"

    def __str__(self) -> str:
        return str(self.value)
