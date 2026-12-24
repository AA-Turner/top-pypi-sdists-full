from enum import StrEnum


class ConnectedServerWholeMoveState(StrEnum):
    DONE = "done"
    ENUMERATING = "enumerating"
    FAILED = "failed"
    HELD = "held"
    MOVING = "moving"

    def __str__(self) -> str:
        return str(self.value)
