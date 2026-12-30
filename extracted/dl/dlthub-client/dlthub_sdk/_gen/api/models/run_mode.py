# Python internals
from enum import StrEnum


class RunMode(StrEnum):
    ALWAYS = "always"
    WHEN_NOT_RUNNING = "when_not_running"

    def __str__(self) -> str:
        return str(self.value)
