from enum import StrEnum


class AlertSeverity(StrEnum):
    ACTION = "action"
    CRITICAL = "critical"
    INFO = "info"

    def __str__(self) -> str:
        return str(self.value)
