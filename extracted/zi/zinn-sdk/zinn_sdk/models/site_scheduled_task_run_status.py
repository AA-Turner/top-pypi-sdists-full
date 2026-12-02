from enum import StrEnum


class SiteScheduledTaskRunStatus(StrEnum):
    FAILED = "failed"
    OK = "ok"
    RUNNING = "running"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"

    def __str__(self) -> str:
        return str(self.value)
