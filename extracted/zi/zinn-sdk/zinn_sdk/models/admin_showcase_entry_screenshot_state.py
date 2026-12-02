from enum import StrEnum


class AdminShowcaseEntryScreenshotState(StrEnum):
    CAPTURING = "capturing"
    FAILED = "failed"
    NONE = "none"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
