from enum import StrEnum


class SiteInstallStateState(StrEnum):
    DONE = "done"
    FAILED = "failed"
    OTHER = "other"
    RUNNING = "running"
    STALLED = "stalled"

    def __str__(self) -> str:
        return str(self.value)
