from enum import StrEnum

class ScheduleReason(StrEnum):
    BUDGET = "budget"
    FAILED = "failed"
    NOTREADYET = "notReadYet"
    OUTOFREACH = "outOfReach"

    def __str__(self) -> str:
        return str(self.value)
