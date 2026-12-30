# Python internals
from enum import StrEnum


class RunExitReason(StrEnum):
    EXTERNAL = "external"
    NULL = "null"
    SYSTEM = "system"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"
    USER = "user"
    USER_TRANSIENT = "user_transient"

    def __str__(self) -> str:
        return str(self.value)
