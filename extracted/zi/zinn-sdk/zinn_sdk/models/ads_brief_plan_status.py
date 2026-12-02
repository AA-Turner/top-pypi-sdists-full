from enum import StrEnum


class AdsBriefPlanStatus(StrEnum):
    EMPTY = "empty"
    PAUSED = "paused"
    PREVIEW = "preview"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
