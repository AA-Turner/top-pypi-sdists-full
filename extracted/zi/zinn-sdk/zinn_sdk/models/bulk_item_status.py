from enum import StrEnum


class BulkItemStatus(StrEnum):
    CANCELLED = "cancelled"
    FAILED = "failed"
    PAUSED = "paused"
    PENDING = "pending"
    SKIPPED = "skipped"
    SUCCEEDED = "succeeded"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
