from enum import StrEnum


class ListDeindexIsolationsState(StrEnum):
    ACTIVE = "active"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
