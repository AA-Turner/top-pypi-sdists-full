from enum import StrEnum


class ConflictError(StrEnum):
    CONFLICT = "conflict"

    def __str__(self) -> str:
        return str(self.value)
