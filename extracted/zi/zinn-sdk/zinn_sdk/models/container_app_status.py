from enum import StrEnum


class ContainerAppStatus(StrEnum):
    CREATED = "created"
    DELETED = "deleted"
    DELETING = "deleting"
    DEPLOYING = "deploying"
    FAILED = "failed"
    RUNNING = "running"
    SLEEPING = "sleeping"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
