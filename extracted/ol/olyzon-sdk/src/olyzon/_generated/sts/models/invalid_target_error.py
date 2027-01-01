from enum import StrEnum


class InvalidTargetError(StrEnum):
    INVALID_TARGET = "invalid_target"

    def __str__(self) -> str:
        return str(self.value)
