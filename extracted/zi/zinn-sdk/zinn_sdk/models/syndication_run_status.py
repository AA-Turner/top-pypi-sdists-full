from enum import StrEnum


class SyndicationRunStatus(StrEnum):
    COMPLETE = "complete"
    HOLDING = "holding"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
