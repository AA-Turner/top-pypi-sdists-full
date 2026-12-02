from enum import StrEnum


class WorkerPhishWatchFindingConfidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"

    def __str__(self) -> str:
        return str(self.value)
