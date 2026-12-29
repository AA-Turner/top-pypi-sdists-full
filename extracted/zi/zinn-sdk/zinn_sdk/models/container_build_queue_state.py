from enum import StrEnum


class ContainerBuildQueueState(StrEnum):
    HELD = "held"
    RESTARTING = "restarting"
    VALUE_0 = ""
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
