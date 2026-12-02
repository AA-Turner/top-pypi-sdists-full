from enum import StrEnum


class SiteServiceState(StrEnum):
    CRASHED = "crashed"
    NOTAPPLICABLE = "notApplicable"
    RUNNING = "running"
    STOPPED = "stopped"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
