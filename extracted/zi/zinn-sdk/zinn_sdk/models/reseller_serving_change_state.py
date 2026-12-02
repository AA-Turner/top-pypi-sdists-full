from enum import StrEnum


class ResellerServingChangeState(StrEnum):
    FAILED = "failed"
    QUEUED = "queued"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
