# Python internals
from enum import StrEnum


class RunSignalStage(StrEnum):
    BUILD = "build"
    RUN = "run"

    def __str__(self) -> str:
        return str(self.value)
