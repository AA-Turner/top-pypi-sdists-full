# Python internals
from enum import StrEnum


class TWorkspaceAccessLocalItemType0(StrEnum):
    ALL = "all"
    EXECUTE = "execute"
    NETWORK = "network"
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
