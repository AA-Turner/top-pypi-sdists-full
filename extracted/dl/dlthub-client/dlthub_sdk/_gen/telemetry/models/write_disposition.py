# Python internals
from enum import StrEnum


class WriteDisposition(StrEnum):
    APPEND = "append"
    MERGE = "merge"
    REPLACE = "replace"

    def __str__(self) -> str:
        return str(self.value)
