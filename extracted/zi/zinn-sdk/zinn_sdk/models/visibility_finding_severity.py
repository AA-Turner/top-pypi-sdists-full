from enum import StrEnum


class VisibilityFindingSeverity(StrEnum):
    CRITICAL = "critical"
    INFO = "info"
    PASS = "pass"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
