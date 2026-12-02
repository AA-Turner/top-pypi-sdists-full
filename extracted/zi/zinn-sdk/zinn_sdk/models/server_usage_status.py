from enum import StrEnum


class ServerUsageStatus(StrEnum):
    CRITICAL = "critical"
    OK = "ok"
    UNMONITORED = "unmonitored"
    WARNING = "warning"
    WATCH = "watch"

    def __str__(self) -> str:
        return str(self.value)
