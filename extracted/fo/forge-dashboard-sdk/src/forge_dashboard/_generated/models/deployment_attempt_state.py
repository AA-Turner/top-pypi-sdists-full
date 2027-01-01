from enum import StrEnum

class DeploymentAttemptState(StrEnum):
    APPROVAL = "approval"
    RUNNING = "running"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
