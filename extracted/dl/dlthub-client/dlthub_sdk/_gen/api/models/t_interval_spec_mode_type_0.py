# Python internals
from enum import StrEnum


class TIntervalSpecModeType0(StrEnum):
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"

    def __str__(self) -> str:
        return str(self.value)
