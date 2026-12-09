from enum import StrEnum


class SiteWordPressCoreUpdateJobState(StrEnum):
    DONE = "done"
    FAILED = "failed"
    IDLE = "idle"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
