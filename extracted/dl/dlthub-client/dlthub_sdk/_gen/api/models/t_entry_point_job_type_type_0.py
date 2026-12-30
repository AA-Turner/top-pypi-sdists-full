# Python internals
from enum import StrEnum


class TEntryPointJobTypeType0(StrEnum):
    BATCH = "batch"
    INTERACTIVE = "interactive"
    STREAM = "stream"

    def __str__(self) -> str:
        return str(self.value)
