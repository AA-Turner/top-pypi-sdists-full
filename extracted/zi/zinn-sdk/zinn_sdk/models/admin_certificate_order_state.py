from enum import StrEnum


class AdminCertificateOrderState(StrEnum):
    AWAITING_VALIDATION = "awaiting_validation"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    FAILED = "failed"
    HELD = "held"
    ISSUED = "issued"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
