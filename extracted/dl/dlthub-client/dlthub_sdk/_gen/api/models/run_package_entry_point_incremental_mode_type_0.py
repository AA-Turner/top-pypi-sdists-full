# Python internals
from enum import StrEnum


class RunPackageEntryPointIncrementalModeType0(StrEnum):
    INTERVAL = "interval"
    PIPELINE = "pipeline"

    def __str__(self) -> str:
        return str(self.value)
