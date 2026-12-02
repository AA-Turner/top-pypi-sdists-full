from enum import StrEnum


class ComputeClusterStatus(StrEnum):
    BOOTSTRAPPING = "bootstrapping"
    FAILED = "failed"
    PENDING = "pending"
    PROVISIONING = "provisioning"
    READY = "ready"
    TERMINATED = "terminated"
    TERMINATING = "terminating"

    def __str__(self) -> str:
        return str(self.value)
