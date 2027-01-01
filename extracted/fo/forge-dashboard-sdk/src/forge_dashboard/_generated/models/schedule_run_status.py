from enum import StrEnum

class ScheduleRunStatus(StrEnum):
    AWAITINGAPPROVAL = "awaitingApproval"
    CANCELLED = "cancelled"
    FAILURE = "failure"
    OTHER = "other"
    QUEUED = "queued"
    RUNNING = "running"
    SKIPPED = "skipped"
    SUCCESS = "success"

    def __str__(self) -> str:
        return str(self.value)
