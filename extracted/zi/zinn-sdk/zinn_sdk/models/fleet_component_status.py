from enum import StrEnum


class FleetComponentStatus(StrEnum):
    CRIT = "crit"
    OK = "ok"
    UNKNOWN = "unknown"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
