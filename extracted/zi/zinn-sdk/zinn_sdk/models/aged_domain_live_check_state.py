from enum import StrEnum


class AgedDomainLiveCheckState(StrEnum):
    AVAILABLE = "available"
    BUSY = "busy"
    HELD = "held"
    PAUSED = "paused"
    SOLD = "sold"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
