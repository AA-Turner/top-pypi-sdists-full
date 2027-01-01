from enum import StrEnum

class DeploymentHistoryEntryState(StrEnum):
    APPROVAL = "approval"
    FAILED = "failed"
    RUNNING = "running"
    SUCCESS = "success"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
