from enum import StrEnum


class ComputeServerRightSizeReason(StrEnum):
    CPU = "cpu"
    GAPS = "gaps"
    HISTORY = "history"
    IDLE = "idle"
    MEMORY = "memory"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
