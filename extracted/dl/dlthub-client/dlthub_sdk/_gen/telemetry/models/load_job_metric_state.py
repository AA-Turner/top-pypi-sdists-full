# Python internals
from enum import StrEnum


class LoadJobMetricState(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"

    def __str__(self) -> str:
        return str(self.value)
