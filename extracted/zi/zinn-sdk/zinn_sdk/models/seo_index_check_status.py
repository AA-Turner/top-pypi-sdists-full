from enum import StrEnum


class SeoIndexCheckStatus(StrEnum):
    COMPLETE = "complete"
    FAILED = "failed"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
