from enum import StrEnum


class Mode(StrEnum):
    GENERAL = "general"

    def __str__(self) -> str:
        return str(self.value)
