from enum import StrEnum


class ContentRunState(StrEnum):
    CANCELLED = "cancelled"
    FAILED = "failed"
    GENERATING = "generating"
    PARTIAL = "partial"
    PAUSED = "paused"
    PENDING = "pending"
    PUBLISHING = "publishing"
    SUCCEEDED = "succeeded"

    def __str__(self) -> str:
        return str(self.value)
