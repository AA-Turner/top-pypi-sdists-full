from enum import StrEnum


class ContainerWakeStateState(StrEnum):
    ASLEEP = "asleep"
    PAUSED = "paused"
    RUNNING = "running"
    UNKNOWN = "unknown"
    WAKING = "waking"

    def __str__(self) -> str:
        return str(self.value)
