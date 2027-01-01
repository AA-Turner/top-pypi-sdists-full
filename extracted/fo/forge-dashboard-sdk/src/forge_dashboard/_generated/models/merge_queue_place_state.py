from enum import StrEnum

class MergeQueuePlaceState(StrEnum):
    DROPPED = "dropped"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
