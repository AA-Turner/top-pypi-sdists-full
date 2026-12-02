from enum import StrEnum


class SupportAgentRunState(StrEnum):
    DONE = "done"
    FAILED = "failed"
    RUNNING = "running"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
