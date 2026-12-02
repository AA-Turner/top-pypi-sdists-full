from enum import StrEnum


class AdminCdnSuspensionAutomoveStatus(StrEnum):
    FAILED = "failed"
    MOVED = "moved"
    MOVING = "moving"
    NOT_ELIGIBLE = "not_eligible"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
