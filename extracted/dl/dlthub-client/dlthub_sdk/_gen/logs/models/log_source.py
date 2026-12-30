# Python internals
from enum import StrEnum


class LogSource(StrEnum):
    RUNNER = "runner"
    SETUP = "setup"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
