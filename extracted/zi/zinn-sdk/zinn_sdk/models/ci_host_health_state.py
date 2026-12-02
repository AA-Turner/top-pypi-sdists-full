from enum import StrEnum


class CiHostHealthState(StrEnum):
    CRITICAL = "critical"
    OK = "ok"
    RETIRED = "retired"
    UNKNOWN = "unknown"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
