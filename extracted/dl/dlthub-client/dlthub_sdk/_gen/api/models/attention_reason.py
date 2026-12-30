# Python internals
from enum import StrEnum


class AttentionReason(StrEnum):
    EMPTY_RUN = "empty_run"
    FAILED = "failed"
    LONG_RUNNING = "long_running"

    def __str__(self) -> str:
        return str(self.value)
