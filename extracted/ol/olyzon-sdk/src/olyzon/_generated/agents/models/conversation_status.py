from enum import StrEnum


class ConversationStatus(StrEnum):
    FAILED = "failed"
    IDLE = "idle"
    RUNNING = "running"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
