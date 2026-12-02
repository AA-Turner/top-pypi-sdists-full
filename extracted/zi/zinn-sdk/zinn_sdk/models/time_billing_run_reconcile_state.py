from enum import StrEnum


class TimeBillingRunReconcileState(StrEnum):
    MISMATCH = "mismatch"
    OK = "ok"
    PENDING = "pending"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
