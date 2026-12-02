from enum import StrEnum


class UptimeMonitorState(StrEnum):
    DOWN = "down"
    PAUSED = "paused"
    UNKNOWN = "unknown"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)
