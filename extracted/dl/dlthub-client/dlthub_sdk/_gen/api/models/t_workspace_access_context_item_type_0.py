# Python internals
from enum import StrEnum


class TWorkspaceAccessContextItemType0(StrEnum):
    ALL = "all"
    DEPLOY = "deploy"
    EXECUTE = "execute"
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
