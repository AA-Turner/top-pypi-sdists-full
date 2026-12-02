from enum import StrEnum


class PaidResourceState(StrEnum):
    CANCELLED = "cancelled"
    IDLE = "idle"
    IN_USE = "in_use"
    LOCKED = "locked"
    RENEWAL_OVERDUE = "renewal_overdue"
    UNATTRIBUTED = "unattributed"

    def __str__(self) -> str:
        return str(self.value)
