from enum import StrEnum


class SeoContentRunStatus(StrEnum):
    COMPLETE = "complete"
    FAILED = "failed"
    PARTIAL = "partial"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
