from enum import StrEnum


class InferenceDeploymentState(StrEnum):
    DEGRADED = "degraded"
    DELETING = "deleting"
    FAILED = "failed"
    PROVISIONING = "provisioning"
    RUNNING = "running"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)
