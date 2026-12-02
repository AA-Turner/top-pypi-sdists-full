from enum import StrEnum


class ComputeServerStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING = "pending"
    PROVISIONING = "provisioning"
    RESIZING = "resizing"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"
    TERMINATING = "terminating"

    def __str__(self) -> str:
        return str(self.value)
