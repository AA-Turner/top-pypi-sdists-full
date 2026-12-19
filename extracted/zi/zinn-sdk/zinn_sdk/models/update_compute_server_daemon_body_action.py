from enum import StrEnum


class UpdateComputeServerDaemonBodyAction(StrEnum):
    RESTART = "restart"
    START = "start"
    STOP = "stop"

    def __str__(self) -> str:
        return str(self.value)
