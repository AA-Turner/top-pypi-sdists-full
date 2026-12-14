from enum import StrEnum


class ContainerAppStatus(StrEnum):
    CREATED = "created"
    DELETED = "deleted"
    DELETING = "deleting"
    DEPLOYING = "deploying"
    FAILED = "failed"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
