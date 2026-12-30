# Python internals
from enum import StrEnum


class RunPackageEntryPointJobTypeType0(StrEnum):
    BATCH = "batch"
    INTERACTIVE = "interactive"
    STREAM = "stream"

    def __str__(self) -> str:
        return str(self.value)
