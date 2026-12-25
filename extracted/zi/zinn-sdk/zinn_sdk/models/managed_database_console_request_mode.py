from enum import StrEnum


class ManagedDatabaseConsoleRequestMode(StrEnum):
    READ = "read"
    WRITE = "write"

    def __str__(self) -> str:
        return str(self.value)
