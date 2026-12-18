from enum import StrEnum


class ListBackupFleetState(StrEnum):
    ALL = "all"
    FAILED = "failed"
    NEVER = "never"
    OK = "ok"
    RUNNING = "running"

    def __str__(self) -> str:
        return str(self.value)
