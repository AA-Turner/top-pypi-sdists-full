from enum import StrEnum


class StoredVideoState(StrEnum):
    FAILED = "failed"
    IDLE = "idle"
    PROCESSING = "processing"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
