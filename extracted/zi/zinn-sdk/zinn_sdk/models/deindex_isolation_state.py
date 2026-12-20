from enum import StrEnum


class DeindexIsolationState(StrEnum):
    ACTIVE = "active"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
