from enum import StrEnum


class MoodleUpgradeRunState(StrEnum):
    FAILED = "failed"
    HELD = "held"
    QUEUED = "queued"
    ROLLED_BACK = "rolled_back"
    RUNNING = "running"
    SUCCEEDED = "succeeded"

    def __str__(self) -> str:
        return str(self.value)
