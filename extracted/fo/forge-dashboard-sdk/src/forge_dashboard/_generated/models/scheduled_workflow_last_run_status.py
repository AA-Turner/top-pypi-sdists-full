from enum import StrEnum

class ScheduledWorkflowLastRunStatus(StrEnum):
    NONE = "none"
    RUN = "run"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
