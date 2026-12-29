from enum import StrEnum


class ContainerFreeDatabaseStatus(StrEnum):
    DELETING = "deleting"
    MOVING = "moving"
    NONE = "none"
    PREPARING = "preparing"
    READY = "ready"
    RESTORING = "restoring"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
