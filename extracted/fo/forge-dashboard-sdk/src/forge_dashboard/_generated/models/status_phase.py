from enum import StrEnum

class StatusPhase(StrEnum):
    READY = "ready"
    STARTING = "starting"
    STOPPING = "stopping"

    def __str__(self) -> str:
        return str(self.value)
