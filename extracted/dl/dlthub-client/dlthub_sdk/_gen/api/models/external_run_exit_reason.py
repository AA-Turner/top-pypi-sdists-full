# Python internals
from enum import StrEnum


class ExternalRunExitReason(StrEnum):
    SYSTEM = "system"
    TIMEOUT = "timeout"
    USER = "user"
    USER_TRANSIENT = "user_transient"

    def __str__(self) -> str:
        return str(self.value)
