# Python internals
from enum import StrEnum


class TWorkspaceAccessDataItemType0(StrEnum):
    ALL = "all"
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
