from enum import StrEnum


class NoneModeMode(StrEnum):
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
