from enum import StrEnum


class ConflictError(StrEnum):
    LOCKED = "locked"

    def __str__(self) -> str:
        return str(self.value)
