from enum import StrEnum


class AdminWordPressCompatRunStatus(StrEnum):
    DISPATCHED = "dispatched"
    ERROR = "error"
    FAILED = "failed"
    PASSED = "passed"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
