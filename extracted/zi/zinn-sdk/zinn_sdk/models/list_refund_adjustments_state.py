from enum import StrEnum


class ListRefundAdjustmentsState(StrEnum):
    ALL = "all"
    APPLIED = "applied"
    DISMISSED = "dismissed"
    HELD = "held"
    SKIPPED = "skipped"
    STAFF_APPLIED = "staff_applied"

    def __str__(self) -> str:
        return str(self.value)
