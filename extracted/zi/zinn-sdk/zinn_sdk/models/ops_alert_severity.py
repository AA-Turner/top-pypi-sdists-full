from enum import StrEnum


class OpsAlertSeverity(StrEnum):
    CRIT = "crit"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
