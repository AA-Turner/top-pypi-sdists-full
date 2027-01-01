from enum import StrEnum

class ApprovalWait(StrEnum):
    NOT_WAITING = "not_waiting"
    UNKNOWN = "unknown"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
